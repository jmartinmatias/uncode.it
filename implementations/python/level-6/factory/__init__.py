"""
factory -- Level 6 Primitive

The dark factory runtime: reads specs, invokes builders, runs council,
retries on failure, locks on success, progresses through levels.
The self-building factory -- the ouroboros.

Composes from L5: agent (autonomous task execution)
Composes from L4: task-engine (DAG-based level progression),
                  event-bus (build events, notifications),
                  data-pipeline (spec ingestion, code generation),
                  bug-detector (quality regression detection)
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set


# -- Module loader -----------------------------------------------------------

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_here = os.path.dirname(os.path.abspath(__file__))
_l5 = os.path.normpath(os.path.join(_here, '..', '..', 'level-5'))
_l4 = os.path.normpath(os.path.join(_here, '..', '..', 'level-4'))

# -- L5 imports --------------------------------------------------------------

_agent_mod = _load_module('l6_fac_agent', os.path.join(_l5, 'agent', '__init__.py'))
Agent = _agent_mod.Agent
AgentConfig = _agent_mod.AgentConfig
PlannerConfig = _agent_mod.PlannerConfig
SafetyConfig = _agent_mod.SafetyConfig
SimpleTool = _agent_mod.SimpleTool
PlanStep = _agent_mod.PlanStep

# -- L4 imports --------------------------------------------------------------

_te_mod = _load_module('l6_fac_te', os.path.join(_l4, 'task-engine', '__init__.py'))
TaskEngine = _te_mod.TaskEngine
TaskEngineConfig = _te_mod.TaskEngineConfig
task_engine = _te_mod.task_engine
Step = _te_mod.Step

_eb_mod = _load_module('l6_fac_eb', os.path.join(_l4, 'event-bus', '__init__.py'))
EventBus = _eb_mod.EventBus
EventBusOptions = _eb_mod.EventBusOptions
event_bus = _eb_mod.event_bus
_settled = _eb_mod.settled  # an async operation ends with its plain listeners told (30 Nov 2026)

_dp_mod = _load_module('l6_fac_dp', os.path.join(_l4, 'data-pipeline', '__init__.py'))
DataPipeline = _dp_mod.DataPipeline
DataPipelineConfig = _dp_mod.DataPipelineConfig
data_pipeline = _dp_mod.data_pipeline

_bd_mod = _load_module('l6_fac_bd', os.path.join(_l4, 'bug-detector', '__init__.py'))
BugDetector = _bd_mod.BugDetector
BugDetectorOptions = _bd_mod.BugDetectorOptions
bug_detector_fn = _bd_mod.bug_detector

_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))
_result_mod = _load_module('l6_fac_result', os.path.join(_l2, 'result', '__init__.py'))


def _is_ok(x: Any) -> bool:
    return type(x).__name__ == 'Ok'


def _is_err(x: Any) -> bool:
    return type(x).__name__ == 'Err'


# -- Build status ------------------------------------------------------------

class BuildPhase(Enum):
    IDLE = 'idle'
    INGESTING = 'ingesting'
    BUILDING = 'building'
    EVALUATING = 'evaluating'
    LOCKING = 'locking'
    FAILED = 'failed'
    COMPLETE = 'complete'


@dataclass
class BuildResult:
    """Outcome of a single build target."""
    target: str
    success: bool
    output: Any = None
    error: Optional[str] = None
    attempts: int = 1
    duration: float = 0.0
    score: Optional[float] = None


@dataclass
class FactoryStatus:
    phase: str = 'idle'
    targets_total: int = 0
    targets_complete: int = 0
    targets_failed: int = 0
    results: List[BuildResult] = field(default_factory=list)


# -- Config ------------------------------------------------------------------

@dataclass
class BuildTarget:
    """A single thing the factory must build."""
    name: str
    spec: str = ''           # spec text or path
    builder_fn: Optional[Callable] = None  # (spec) -> code
    validator_fn: Optional[Callable] = None  # (code) -> bool, or a score 0-1
    depends_on: List[str] = field(default_factory=list)


@dataclass
class FactoryConfig:
    name: str = 'factory'
    targets: List[BuildTarget] = field(default_factory=list)
    max_retries: int = 3          # tries after the first: a build tries max_retries + 1 times
    lock_threshold: float = 0.8   # a score that locks the target (True counts as 1, False as 0)
    max_parallel: int = 4
    agent_config: Optional[AgentConfig] = None
    on_build: Optional[Callable] = None   # hook: (target, result) -> None
    on_complete: Optional[Callable] = None  # hook: (results) -> None


# -- Factory -----------------------------------------------------------------

class Factory:
    """
    Level 6 dark factory runtime. Reads specs, builds code, evaluates
    quality, retries failures, locks successes.

    Usage::

        async with Factory(FactoryConfig(
            targets=[BuildTarget(name='widget', spec='make a widget')],
        )) as fab:
            results = await fab.build_all()
    """

    def __init__(self, config: Optional[FactoryConfig] = None):
        self._config = config or FactoryConfig()
        self._status = FactoryStatus()
        self._results: Dict[str, BuildResult] = {}
        self._locked: Set[str] = set()

        # Compose L4 organs
        self._event_bus = event_bus(EventBusOptions(persistent=True))
        self._task_engine = task_engine(TaskEngineConfig())
        # Bug detector requires target/rules/alert_fn; we wire a no-op for now
        self._bug_detector = None  # lazy-init when quality checks needed

        # Build agent with factory tools
        self._agent = Agent(self._config.agent_config or AgentConfig(
            name=f'{self._config.name}-agent',
        ))

    # -- Async context manager -----------------------------------------------

    async def __aenter__(self) -> 'Factory':
        self._event_bus.publish('factory.starting', {'name': self._config.name})
        self._status.phase = 'idle'
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        self._event_bus.publish('factory.stopped', {'name': self._config.name})

    # -- Core API ------------------------------------------------------------

    @_settled
    async def build_all(self) -> List[BuildResult]:
        """Build all targets respecting dependencies. Returns results."""
        targets = {t.name: t for t in self._config.targets}
        self._status.targets_total = len(targets)
        self._status.targets_complete = 0
        self._status.targets_failed = 0
        self._status.results = []

        self._event_bus.publish('factory.build_all', {
            'targets': list(targets.keys()),
        })

        # Build DAG steps. A target is built only when everything below it (what it depends on, and
        # what that depends on) is locked, as levels are built in order; until
        # 29 Nov 2026 a failed build was a normal result to the task engine, so the targets that
        # depend on it were built on top of it.
        te_steps = []
        for t in self._config.targets:
            captured = t

            async def make_build_fn(input_data, _t=captured):
                if all(d in self._locked for d in self._below(_t.name)):
                    return await self._build_target(_t)
                self._event_bus.publish('target.skipped', {'target': _t.name, 'reason': 'a dependency is not locked'})
                return None

            te_steps.append(Step(
                name=captured.name,
                fn=make_build_fn,
                depends_on=captured.depends_on,
            ))

        if te_steps:
            wf_name = f'factory-build-{uuid.uuid4().hex[:8]}'
            self._task_engine.define(wf_name, te_steps)
            self._status.phase = BuildPhase.BUILDING.value
            await self._task_engine.run(wf_name, None)

        self._status.phase = BuildPhase.COMPLETE.value
        results = list(self._results.values())
        self._status.results = results

        if self._config.on_complete:
            hook = self._config.on_complete(results)
            if asyncio.iscoroutine(hook):
                await hook

        return results

    def _below(self, name: str) -> Set[str]:
        """Everything a target depends on, all the way down."""
        deps = {t.name: t.depends_on for t in self._config.targets}
        seen: Set[str] = set()
        todo = list(deps.get(name, []))
        while todo:
            d = todo.pop()
            if d not in seen:
                seen.add(d)
                todo.extend(deps.get(d, []))
        return seen

    @_settled
    async def build_one(self, name: str) -> BuildResult:
        """Build a single target by name."""
        target = None
        for t in self._config.targets:
            if t.name == name:
                target = t
                break
        if target is None:
            return BuildResult(target=name, success=False, error='Target not found')

        return await self._build_target(target)

    async def _build_target(self, target: BuildTarget) -> BuildResult:
        """Build one target: the rules proved in Lean (Level6.lean, `factory_*`). A locked target is
        not built again; a build tries at most max_retries + 1 times and locks at the first try whose
        score reaches lock_threshold; it fails only when every try was used. Until 29 Nov 2026 a
        locked target was built again on every call, max_retries counted the tries (3 tries, not 3
        retries), and a validator could only say yes or no."""
        if target.name in self._locked:
            return self._results[target.name]
        self._event_bus.publish('target.building', {'target': target.name})
        start = time.monotonic()
        last_error = None
        score: Optional[float] = None
        tries = self._config.max_retries + 1

        for attempt in range(1, tries + 1):
            try:
                self._status.phase = BuildPhase.INGESTING.value
                spec = target.spec

                self._status.phase = BuildPhase.BUILDING.value
                if target.builder_fn:
                    output = target.builder_fn(spec)
                    if asyncio.iscoroutine(output):
                        output = await output
                else:
                    result = await self._agent.run(spec)
                    if _is_ok(result):
                        output = result.value
                    else:
                        raise Exception(
                            str(result.error) if hasattr(result, 'error') else 'Build failed'
                        )

                self._status.phase = BuildPhase.EVALUATING.value
                score = 1.0
                if target.validator_fn:
                    valid = target.validator_fn(output)
                    if asyncio.iscoroutine(valid):
                        valid = await valid
                    score = (1.0 if valid else 0.0) if isinstance(valid, bool) else float(valid)
                if not score >= self._config.lock_threshold:  # NaN does not lock
                    raise ValueError(f'Score {score} below the lock threshold for {target.name}')

                self._status.phase = BuildPhase.LOCKING.value
                build_result = BuildResult(target=target.name, success=True, output=output,
                                           attempts=attempt, duration=time.monotonic() - start, score=score)
                self._results[target.name] = build_result
                self._locked.add(target.name)
                self._status.targets_complete += 1
                self._event_bus.publish('target.locked', {'target': target.name, 'attempts': attempt})
                if self._config.on_build:
                    hook = self._config.on_build(target, build_result)
                    if asyncio.iscoroutine(hook):
                        await hook
                return build_result

            except Exception as e:
                last_error = str(e)
                self._event_bus.publish('target.retry', {
                    'target': target.name,
                    'attempt': attempt,
                    'error': last_error,
                })

        build_result = BuildResult(target=target.name, success=False, error=last_error,
                                   attempts=tries, duration=time.monotonic() - start, score=score)
        self._results[target.name] = build_result
        self._status.targets_failed += 1
        self._status.phase = BuildPhase.FAILED.value
        self._event_bus.publish('target.failed', {'target': target.name, 'error': last_error})
        return build_result

    # -- Query ---------------------------------------------------------------

    def status(self) -> FactoryStatus:
        return self._status

    def is_locked(self, name: str) -> bool:
        return name in self._locked

    def result(self, name: str) -> Optional[BuildResult]:
        return self._results.get(name)

    def on(self, event: str, fn: Callable) -> Callable:
        return self._event_bus.subscribe(event, fn)

    # -- Organ accessors -----------------------------------------------------

    @property
    def agent(self) -> Agent:
        return self._agent

    @property
    def bus(self) -> EventBus:
        return self._event_bus

    @property
    def engine(self) -> TaskEngine:
        return self._task_engine


# -- Factory function --------------------------------------------------------

def factory(config: Optional[FactoryConfig] = None) -> Factory:
    """Create a factory instance."""
    return Factory(config)


__all__ = [
    'factory',
    'Factory',
    'FactoryConfig',
    'FactoryStatus',
    'BuildTarget',
    'BuildResult',
    'BuildPhase',
]
