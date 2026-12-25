"""
task-engine — Level 4 Primitive

DAG workflow orchestrator with dependencies, parallel steps,
pause/resume, human-in-the-loop, and retry.

Composes from L3: state-machine, pipeline, queue, worker, store
Composes from L2: result
"""

from __future__ import annotations

import asyncio
import importlib.util
import inspect
import os
import sys
import time
import uuid
from dataclasses import dataclass, field
from typing import (
    Any, Callable, Dict, List, Optional, Set, Union,
)

# ─── Module loader ────────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_l3 = os.path.normpath(os.path.join(_here, '..', '..', 'level-3'))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# ─── L3 imports ───────────────────────────────────────────────────────────────

_sm_mod = _load_module('l4_te_sm', os.path.join(_l3, 'state-machine', '__init__.py'))
state_machine = _sm_mod.state_machine

_pipeline_mod = _load_module('l4_te_pipeline', os.path.join(_l3, 'pipeline', '__init__.py'))
_queue_mod = _load_module('l4_te_queue', os.path.join(_l3, 'queue', '__init__.py'))
_worker_mod = _load_module('l4_te_worker', os.path.join(_l3, 'worker', '__init__.py'))
_store_mod = _load_module('l4_te_store', os.path.join(_l3, 'store', '__init__.py'))
Store = _store_mod.Store

# ─── L2 imports ───────────────────────────────────────────────────────────────

_result_mod = _load_module('l4_te_result', os.path.join(_l2, 'result', '__init__.py'))
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err

_emitter_mod = _load_module('l4_te_emitter', os.path.join(_l2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter


def _is_ok(x):
    return type(x).__name__ == 'Ok'

def _is_err(x):
    return type(x).__name__ == 'Err'

# ─── Data types ───────────────────────────────────────────────────────────────

# What a step gives back when it did not start because another had failed.
_NOT_STARTED = object()


@dataclass
class Step:
    name: str
    fn: Optional[Callable] = None  # None for human steps
    depends_on: List[str] = field(default_factory=list)
    step_type: str = 'auto'  # 'auto', 'human', 'parallel'
    # None: the engine's retries. Until 29 Nov 2026 the default was 0, read as "not set", so a
    # step could not ask for no retries when the engine had some.
    retries: Optional[int] = None


@dataclass
class WorkflowDef:
    name: str
    steps: List[Step]


@dataclass
class StepStatus:
    name: str
    status: str = 'pending'  # 'pending', 'running', 'completed', 'failed', 'waiting', 'skipped'
    output: Any = None
    error: Optional[str] = None
    started_at: Optional[float] = None
    completed_at: Optional[float] = None


@dataclass
class WorkflowStatus:
    id: str
    name: str
    status: str = 'pending'  # 'pending', 'running', 'completed', 'failed', 'paused', 'cancelled'
    steps: Dict[str, StepStatus] = field(default_factory=dict)
    input: Any = None
    output: Any = None
    created_at: float = field(default_factory=time.time)
    completed_at: Optional[float] = None


@dataclass
class TaskEngineConfig:
    concurrency: int = 4
    retries: int = 0
    persistence: bool = False


def _being_cancelled(e: BaseException) -> bool:
    """True when this step's task itself is being cancelled, not something the step waited for."""
    cancelling = getattr(asyncio.current_task(), 'cancelling', None)  # Python 3.11 on; before, no telling
    return isinstance(e, asyncio.CancelledError) and (cancelling is None or cancelling() > 0)


# ─── Task Engine ──────────────────────────────────────────────────────────────

class TaskEngine:
    """
    DAG workflow orchestrator composing state-machine, pipeline, queue,
    worker, and store.

    Usage:
        engine = task_engine(TaskEngineConfig(concurrency=4))
        engine.define('deploy', [
            Step(name='build', fn=build_fn),
            Step(name='test', fn=test_fn, depends_on=['build']),
            Step(name='deploy', fn=deploy_fn, depends_on=['test']),
        ])
        result = await engine.run('deploy', {'branch': 'main'})
    """

    def __init__(self, config: TaskEngineConfig):
        self._config = config
        self._emitter = Emitter()
        self._workflows: Dict[str, WorkflowDef] = {}
        self._runs: Dict[str, WorkflowStatus] = {}
        self._inject_futures: Dict[str, asyncio.Future] = {}  # key: f"{run_id}:{step_name}"
        self._run_tasks: Dict[str, List[asyncio.Task]] = {}  # run_id -> active tasks
        # A concurrency below 1 counts as 1 (6 Dec 2026: 0 made a semaphore nobody could take, so
        # the first step waited for ever; Go already counted it as 1).
        self._semaphore = asyncio.Semaphore(max(1, config.concurrency))

    def define(self, name: str, steps: List[Step]) -> None:
        """Register a workflow template. Refuses two steps with one name, a dependency on a step
        that does not exist, and a cycle, as TypeScript and Go do (until 29 Nov 2026 such a workflow
        was accepted, and its run gave Ok with those steps never run)."""
        names = [s.name for s in steps]
        if len(set(names)) != len(names):
            raise ValueError(f'Workflow {name!r}: two steps share a name')
        known = set(names)
        for s in steps:
            for d in s.depends_on:
                if d not in known:
                    raise ValueError(f'Workflow {name!r}: step {s.name!r} depends on unknown step {d!r}')
        done: Set[str] = set()
        left = list(steps)
        while left:
            ready = [s for s in left if all(d in done for d in s.depends_on)]
            if not ready:
                raise ValueError(f'Workflow {name!r}: a cycle among {sorted(s.name for s in left)}')
            done.update(s.name for s in ready)
            left = [s for s in left if s.name not in done]
        self._workflows[name] = WorkflowDef(name=name, steps=steps)

    async def run(self, name: str, input_data: Any = None) -> Union[Ok, Err]:
        """Execute a workflow by name. Returns Ok(output) or Err(error)."""
        wf_def = self._workflows.get(name)
        if wf_def is None:
            return err(Exception(f'Workflow not found: {name}'))

        run_id = str(uuid.uuid4())
        wf_status = WorkflowStatus(
            id=run_id,
            name=name,
            status='running',
            input=input_data,
        )

        # Initialize step statuses
        for step in wf_def.steps:
            wf_status.steps[step.name] = StepStatus(name=step.name)

        self._runs[run_id] = wf_status

        try:
            result = await self._execute_workflow(run_id, wf_def, input_data)
            if _is_ok(result):
                wf_status.status = 'completed'
                wf_status.output = result.value
                wf_status.completed_at = time.time()
                self._emitter.emit('workflow:complete', {'id': run_id, 'output': result.value})
            elif wf_status.status == 'cancelled':
                # Until 25 Dec 2026 a cancelled run ended as failed, with 'workflow:failed'.
                wf_status.completed_at = time.time()
            else:
                wf_status.status = 'failed'
                wf_status.completed_at = time.time()
                self._emitter.emit('workflow:failed', {'id': run_id, 'error': result.error})
            return result
        except asyncio.CancelledError:
            wf_status.status = 'cancelled'
            return err(Exception('Workflow cancelled'))
        except Exception as e:
            wf_status.status = 'failed'
            wf_status.completed_at = time.time()
            return err(e)

    def run_id(self, run_id: str) -> Optional[WorkflowStatus]:
        """Get workflow status by run ID."""
        return self._runs.get(run_id)

    def pause(self, run_id: str) -> None:
        """Pause a workflow."""
        wf = self._runs.get(run_id)
        if wf and wf.status == 'running':
            wf.status = 'paused'
            self._emitter.emit('workflow:paused', {'id': run_id})

    def resume(self, run_id: str) -> None:
        """Resume a paused workflow."""
        wf = self._runs.get(run_id)
        if wf and wf.status == 'paused':
            wf.status = 'running'
            self._emitter.emit('workflow:resumed', {'id': run_id})

    def cancel(self, run_id: str) -> None:
        """Cancel a workflow."""
        wf = self._runs.get(run_id)
        if wf and wf.status in ('running', 'paused'):
            wf.status = 'cancelled'
            self._emitter.emit('workflow:cancelled', {'id': run_id})
            # Cancel active tasks
            for task in self._run_tasks.get(run_id, []):
                if not task.done():
                    task.cancel()
            # Resolve any waiting inject futures
            for key, fut in list(self._inject_futures.items()):
                if key.startswith(f'{run_id}:') and not fut.done():
                    fut.set_exception(Exception('Workflow cancelled'))

    def inject(self, run_id: str, step_name: str, data: Any) -> None:
        """Provide data for a human-in-the-loop step."""
        key = f'{run_id}:{step_name}'
        fut = self._inject_futures.get(key)
        if fut and not fut.done():
            fut.set_result(data)

    def list_runs(self, status_filter: Optional[str] = None) -> List[WorkflowStatus]:
        """List workflow runs, optionally filtered by status."""
        runs = list(self._runs.values())
        if status_filter:
            runs = [r for r in runs if r.status == status_filter]
        return runs

    def on(self, event: str, fn: Callable) -> Callable:
        return self._emitter.on(event, fn)

    # ── Internal execution ────────────────────────────────────────────────────

    def _find_ready_steps(
        self, wf_def: WorkflowDef, wf_status: WorkflowStatus, completed_steps: Set[str],
    ) -> List[Step]:
        """Identify steps whose dependencies are all satisfied."""
        ready: List[Step] = []
        for step in wf_def.steps:
            if step.name in completed_steps:
                continue
            ss = wf_status.steps[step.name]
            if ss.status in ('failed', 'skipped'):
                completed_steps.add(step.name)
                continue
            has_failed_dep = any(
                wf_status.steps.get(d, StepStatus(name=d)).status == 'failed'
                for d in step.depends_on
            )
            if has_failed_dep:
                wf_status.steps[step.name].status = 'skipped'
                completed_steps.add(step.name)
                continue
            if all(d in completed_steps for d in step.depends_on) and ss.status == 'pending':
                ready.append(step)
        return ready

    def _resolve_step_input(self, step: Step, input_data: Any, step_outputs: Dict[str, Any]) -> Any:
        """Build the input value for a step from its dependency outputs."""
        if step.depends_on:
            dep_data = {dep: step_outputs.get(dep) for dep in step.depends_on}
            if len(step.depends_on) == 1:
                return dep_data[step.depends_on[0]]
            return dep_data
        return input_data

    def _handle_step_result(
        self, step: Step, result: Any, wf_status: WorkflowStatus,
        completed_steps: Set[str], step_outputs: Dict[str, Any],
    ) -> Optional[Union[Ok, Err]]:
        """Process a single step's result, updating status. Returns Err on cancellation."""
        if result is _NOT_STARTED:
            return None
        if isinstance(result, asyncio.CancelledError):
            wf_status.steps[step.name].status = 'failed'
            wf_status.steps[step.name].error = 'Cancelled'
            completed_steps.add(step.name)
            if wf_status.status == 'cancelled':
                return err(Exception('Workflow cancelled'))
        elif isinstance(result, Exception):
            wf_status.steps[step.name].status = 'failed'
            wf_status.steps[step.name].error = str(result)
            completed_steps.add(step.name)
        elif _is_err(result):
            wf_status.steps[step.name].status = 'failed'
            wf_status.steps[step.name].error = str(result.error)
            completed_steps.add(step.name)
        elif _is_ok(result):
            wf_status.steps[step.name].status = 'completed'
            wf_status.steps[step.name].output = result.value
            wf_status.steps[step.name].completed_at = time.time()
            step_outputs[step.name] = result.value
            completed_steps.add(step.name)
        else:
            wf_status.steps[step.name].status = 'completed'
            wf_status.steps[step.name].output = result
            wf_status.steps[step.name].completed_at = time.time()
            step_outputs[step.name] = result
            completed_steps.add(step.name)
        return None

    def _resolve_deadlock(
        self, wf_def: WorkflowDef, wf_status: WorkflowStatus, completed_steps: Set[str],
    ) -> bool:
        """Handle stalled workflows. Returns True if workflow should break."""
        all_done = all(
            wf_status.steps[s.name].status in ('completed', 'failed', 'skipped')
            for s in wf_def.steps
        )
        if all_done:
            return True
        remaining = [s for s in wf_def.steps if s.name not in completed_steps]
        if remaining:
            for s in remaining:
                has_failed_dep = any(
                    wf_status.steps.get(d, StepStatus(name=d)).status == 'failed'
                    for d in s.depends_on
                )
                if has_failed_dep:
                    wf_status.steps[s.name].status = 'skipped'
                    completed_steps.add(s.name)
            if not any(
                s.name not in completed_steps
                and all(d in completed_steps for d in s.depends_on)
                for s in wf_def.steps
            ):
                return True
        return False

    async def _execute_workflow(self, run_id: str, wf_def: WorkflowDef, input_data: Any) -> Union[Ok, Err]:
        wf_status = self._runs[run_id]
        step_outputs: Dict[str, Any] = {'__input__': input_data}
        completed_steps: Set[str] = set()

        while len(completed_steps) < len(wf_def.steps):
            if wf_status.status == 'cancelled':
                return err(Exception('Workflow cancelled'))

            await self._while_paused(wf_status)
            if wf_status.status == 'cancelled':
                return err(Exception('Workflow cancelled'))

            ready = self._find_ready_steps(wf_def, wf_status, completed_steps)

            if not ready:
                if self._resolve_deadlock(wf_def, wf_status, completed_steps):
                    break
                continue

            # Execute ready steps in parallel
            tasks = [
                self._execute_step(run_id, step, self._resolve_step_input(step, input_data, step_outputs))
                for step in ready
            ]
            async_tasks = [asyncio.ensure_future(t) for t in tasks]
            self._run_tasks[run_id] = async_tasks
            results = await asyncio.gather(*async_tasks, return_exceptions=True)
            self._run_tasks.pop(run_id, None)

            for step, result in zip(ready, results):
                early_return = self._handle_step_result(step, result, wf_status, completed_steps, step_outputs)
                if early_return is not None:
                    return early_return
            # A wave that ends with a step failed ends the workflow: nothing more starts, as in
            # TypeScript and Go. Until 29 Nov 2026 the run went on, and a step two levels below a
            # failed one ran (its dependency had been skipped, and skipped counted as done).
            if any(wf_status.steps[s.name].status == 'failed' for s in ready):
                for s in wf_def.steps:
                    if wf_status.steps[s.name].status == 'pending':
                        wf_status.steps[s.name].status = 'skipped'
                return err(Exception('One or more steps failed'))

        # Check final status
        if any(s.status == 'failed' for s in wf_status.steps.values()):
            return err(Exception('One or more steps failed'))

        # Output is the last completed step's output
        last_output = input_data
        for step in wf_def.steps:
            if step.name in step_outputs:
                last_output = step_outputs[step.name]
        return ok(last_output)

    @staticmethod
    async def _while_paused(wf_status: WorkflowStatus) -> None:
        while wf_status.status == 'paused':
            await asyncio.sleep(0.05)

    def _a_step_failed(self, wf_status: WorkflowStatus) -> bool:
        return any(s.status == 'failed' for s in wf_status.steps.values())

    def _begin(self, run_id: str, step: Step) -> StepStatus:
        step_status = self._runs[run_id].steps[step.name]
        step_status.status = 'running'
        step_status.started_at = time.time()
        self._emitter.emit('step:start', {'run_id': run_id, 'step': step.name})
        return step_status

    async def _execute_step(self, run_id: str, step: Step, input_data: Any) -> Union[Ok, Err]:
        wf_status = self._runs[run_id]
        # Once a step has failed, no other step starts (until 29 Nov 2026 the rest of its wave did).
        if self._a_step_failed(wf_status):
            return _NOT_STARTED

        if step.step_type == 'human':
            step_status = self._begin(run_id, step)
            step_status.status = 'waiting'
            self._emitter.emit('waiting', {'run_id': run_id, 'step': step.name})

            loop = asyncio.get_running_loop()
            key = f'{run_id}:{step.name}'
            fut: asyncio.Future = loop.create_future()
            self._inject_futures[key] = fut

            try:
                data = await fut
                step_status.output = data
                self._emitter.emit('step:complete', {'run_id': run_id, 'step': step.name, 'output': data})
                return ok(data)
            except Exception as e:
                self._emitter.emit('step:error', {'run_id': run_id, 'step': step.name, 'error': e})
                return err(e)
            finally:
                self._inject_futures.pop(key, None)

        # Auto step
        # Retries below zero count as none, the engine's and a step's own alike (6 Dec 2026: -1
        # made no try at all, and the step "failed" with no error and without having run).
        max_attempts = max(0, self._config.retries if step.retries is None else step.retries) + 1
        last_error = None
        # A step holds its place among the `concurrency` running ones for all its tries, and looks
        # for a failure once it has that place.
        # A paused run starts no step, as in TypeScript and Go (until 25 Dec 2026 the rest of a wave
        # started all the same), and it waits without a place, which another run may need.
        while True:
            await self._while_paused(wf_status)
            async with self._semaphore:
                if self._a_step_failed(wf_status):
                    return _NOT_STARTED
                if wf_status.status == 'paused':
                    continue
                self._begin(run_id, step)
                for attempt in range(max_attempts):
                    try:
                        # Waited for when it must be, whatever gave it. Until 25 Dec 2026 only what an
                        # `async def` gave was: a lambda round one "completed" with a coroutine that had
                        # never run as its output.
                        result = step.fn(input_data)
                        if inspect.isawaitable(result):
                            result = await result
                        self._emitter.emit('step:complete', {'run_id': run_id, 'step': step.name, 'output': result})
                        return ok(result)
                    except (Exception, asyncio.CancelledError) as e:
                        if _being_cancelled(e):
                            raise
                        last_error = e
                break

        # Marked failed at once, so the steps after it see the failure before they start.
        wf_status.steps[step.name].status = 'failed'
        self._emitter.emit('step:error', {'run_id': run_id, 'step': step.name, 'error': last_error})
        return err(last_error)


# ─── Factory ──────────────────────────────────────────────────────────────────

def task_engine(config: Optional[TaskEngineConfig] = None) -> TaskEngine:
    """Create a task engine."""
    return TaskEngine(config or TaskEngineConfig())


__all__ = [
    'task_engine',
    'TaskEngine',
    'TaskEngineConfig',
    'Step',
    'WorkflowDef',
    'WorkflowStatus',
    'StepStatus',
]
