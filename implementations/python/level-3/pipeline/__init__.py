"""
pipeline — Level 3 Primitive
Multi-stage data processing with error handling and rollback.

Composes from L2:
  - result (Ok/Err) for run() return type
  - emitter (Emitter) for events
  - validator for stage validation
"""

from __future__ import annotations

import asyncio
import inspect
import importlib.util
import os
import sys
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

# ─── Load L2 modules via importlib (path has a dash) ──────────────────────────

def _load_module(name: str, path: str):
    """Load a module from a file path, registering it in sys.modules."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # register BEFORE exec to handle self-referencing
    spec.loader.exec_module(mod)
    return mod


_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
_L2 = os.path.join(_ROOT, 'implementations', 'python', 'level-2')

_emitter_mod = _load_module('emitter', os.path.join(_L2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter

_validator_mod = _load_module('validator', os.path.join(_L2, 'validator', '__init__.py'))
validator = _validator_mod.validator
validate = _validator_mod.validate

# Use the validator module's Ok/Err which have .is_ok()/.is_err()/.unwrap() methods
Ok = _validator_mod.Ok
Err = _validator_mod.Err

# ─── Error types ───────────────────────────────────────────────────────────────

@dataclass
class PipelineError:
    """Detailed information about a pipeline stage failure.

    Attributes:
        stage: Name of the stage that failed.
        input: The input that was passed to the failing stage.
        error: The exception raised by the stage.
    """
    stage: str
    input: Any
    error: Exception

    def __repr__(self) -> str:
        return f"PipelineError(stage={self.stage!r}, error={self.error!r})"


# ─── Stage definition ──────────────────────────────────────────────────────────

@dataclass
class StageOptions:
    """Per-stage configuration.

    Attributes:
        validate: Optional validator ``fn(input) -> Result``.
        retry: Number of extra retry attempts on failure.
        timeout: Per-stage timeout in seconds.
        rollback: Undo function ``(input, error) -> None``, or ``(input, error, output=...)``: a parameter named ``output`` is given the stage's output (may be async).
    """
    validate: Optional[Any] = None
    retry: int = 0
    timeout: Optional[float] = None
    rollback: Optional[Callable] = None


@dataclass
class StageDefinition:
    name: str
    fn: Callable
    options: StageOptions = field(default_factory=StageOptions)


# ─── Rollback helper ───────────────────────────────────────────────────────────

def _takes_output(fn: Callable) -> bool:
    """Whether a rollback asks for the stage's output: it has a parameter named `output` (or takes
    any keyword). By name, not by count: a rollback like `lambda inp, err, i=i: ...`, which has a
    third parameter of its own, must not be handed the output in its place."""
    try:
        params = inspect.signature(fn).parameters.values()
    except (TypeError, ValueError):
        return False
    return any(p.kind is p.VAR_KEYWORD or (p.name == 'output' and p.kind is not p.POSITIONAL_ONLY) for p in params)


async def _rollback_completed(
    completed: List[Dict[str, Any]], error: Any = None
) -> None:
    """Undo the completed stages, newest first. A rollback is given the stage's input and the error
    that stopped the pipeline, as the spec says (until 30 Nov 2026 Python gave the input and the
    stage's output); one with a parameter named `output` is also given the output, which an undo of
    what the stage made needs."""
    for entry in reversed(completed):
        stage: StageDefinition = entry['stage']
        if stage.options.rollback is not None:
            try:
                fn = stage.options.rollback
                result = fn(entry['input'], error, output=entry['output']) if _takes_output(fn) else fn(entry['input'], error)
                if asyncio.iscoroutine(result):
                    await result
            except Exception:
                pass  # ignore rollback errors


# ─── Stage execution helper ────────────────────────────────────────────────────

async def _run_stage_fn(fn: Callable, input_val: Any) -> Any:
    result = fn(input_val)
    if asyncio.iscoroutine(result):
        return await result
    return result


# ─── Pipeline Builder ──────────────────────────────────────────────────────────

class PipelineBuilder:
    """Immutable builder for constructing a Pipeline."""

    def __init__(
        self,
        stages: List[StageDefinition],
        error_handler: Optional[Callable] = None,
        emitter: Optional[Any] = None,
    ):
        self._stages = stages
        self._error_handler = error_handler
        self._emitter = emitter or Emitter()

    def stage(
        self,
        name: str,
        fn: Callable,
        options: Optional[StageOptions] = None,
    ) -> 'PipelineBuilder':
        """Add a stage; returns a new builder (immutable)."""
        opts = options or StageOptions()
        new_stages = self._stages + [StageDefinition(name=name, fn=fn, options=opts)]
        return PipelineBuilder(new_stages, self._error_handler, self._emitter)

    def on_error(self, handler: Callable) -> 'PipelineBuilder':
        """Set an error handler; returns a new builder."""
        return PipelineBuilder(self._stages, handler, self._emitter)

    def build(self) -> 'Pipeline':
        """Build the Pipeline instance."""
        # Each pipeline gets its own listeners (until 29 Nov 2026 every pipeline built from one
        # builder shared them, so a listener on one heard the runs of another).
        return Pipeline(
            stages=list(self._stages),
            error_handler=self._error_handler,
            emitter=Emitter(),
        )


# ─── Pipeline ─────────────────────────────────────────────────────────────────

class Pipeline:
    """Executable pipeline produced by PipelineBuilder.build()."""

    def __init__(
        self,
        stages: List[StageDefinition],
        error_handler: Optional[Callable],
        emitter: Any,
    ):
        self._stages = stages
        self._error_handler = error_handler
        self._emitter = emitter

    def run_dry(self, _input: Any) -> List[str]:
        """Return stage names without executing any stage fn."""
        return [s.name for s in self._stages]

    def on(self, event: str, handler: Callable) -> Callable:
        """Subscribe to pipeline events. Returns unsubscribe function."""
        return self._emitter.on(event, handler)

    async def run(self, input_val: Any):
        """
        Execute all stages in order.

        Returns Ok(output) on success, Err(PipelineError) on failure.
        """
        current = input_val
        completed: List[Dict[str, Any]] = []

        for stage in self._stages:
            stage_input = current
            self._emitter.emit('stage:start', {'stage': stage.name, 'input': stage_input})

            # Validation
            if stage.options.validate is not None:
                v_result = stage.options.validate(stage_input)
                if v_result.is_err():
                    pipeline_err = PipelineError(
                        stage=stage.name,
                        input=stage_input,
                        error=ValueError(v_result.unwrap_err()),
                    )
                    self._emitter.emit('stage:error', pipeline_err)
                    self._emitter.emit('pipeline:error', pipeline_err)
                    if self._error_handler:
                        self._error_handler(pipeline_err)
                    await _rollback_completed(completed, pipeline_err)
                    return Err(pipeline_err)

            # Execute with optional retry and timeout
            # A retry count is rounded down, and one below zero or not a number counts as none
            # (until 29 Nov 2026 one below zero ran no attempt and crashed with UnboundLocalError).
            r = stage.options.retry
            ok_number = isinstance(r, (int, float)) and not isinstance(r, bool) and r == r and r != float('inf')
            max_attempts = 1 + (int(r) if ok_number and r > 0 else 0)
            last_exc: Optional[Exception] = None

            for attempt in range(max_attempts):
                try:
                    # A timeout of 0 means none, as in TypeScript and Go (until 29 Nov 2026 it
                    # failed every call at once).
                    if stage.options.timeout is not None and stage.options.timeout > 0:
                        output = await asyncio.wait_for(
                            _run_stage_fn(stage.fn, stage_input),
                            timeout=stage.options.timeout,
                        )
                    else:
                        output = await _run_stage_fn(stage.fn, stage_input)
                    last_exc = None
                    break
                except Exception as exc:
                    last_exc = exc
                    if attempt < max_attempts - 1:
                        continue  # retry

            if last_exc is not None:
                pipeline_err = PipelineError(
                    stage=stage.name,
                    input=stage_input,
                    error=last_exc,
                )
                self._emitter.emit('stage:error', pipeline_err)
                self._emitter.emit('pipeline:error', pipeline_err)
                if self._error_handler:
                    self._error_handler(pipeline_err)
                await _rollback_completed(completed, pipeline_err)
                return Err(pipeline_err)

            completed.append({'stage': stage, 'input': stage_input, 'output': output})
            current = output
            self._emitter.emit('stage:complete', {'stage': stage.name, 'input': stage_input, 'output': output})

        self._emitter.emit('pipeline:complete', {'output': current})
        return Ok(current)


# ─── Public API ────────────────────────────────────────────────────────────────

def pipeline() -> PipelineBuilder:
    """Create a new pipeline builder."""
    return PipelineBuilder(stages=[])


__all__ = [
    'pipeline',
    'Pipeline',
    'PipelineBuilder',
    'PipelineError',
    'StageOptions',
]
