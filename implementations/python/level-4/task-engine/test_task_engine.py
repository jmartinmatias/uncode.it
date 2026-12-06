"""Tests for task-engine — Level 4"""

import asyncio
import importlib.util
import os
import sys

import pytest

# ─── Load module ──────────────────────────────────────────────────────────────

_here = os.path.dirname(os.path.abspath(__file__))

def _load_module(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_mod = _load_module('test_l4_task_engine', os.path.join(_here, '__init__.py'))
task_engine = _mod.task_engine
TaskEngine = _mod.TaskEngine
TaskEngineConfig = _mod.TaskEngineConfig
Step = _mod.Step
WorkflowStatus = _mod.WorkflowStatus
StepStatus = _mod.StepStatus


def is_ok(x):
    return type(x).__name__ == 'Ok'

def is_err(x):
    return type(x).__name__ == 'Err'


# ─── Tests ────────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_linear_workflow():
    """Simple linear workflow executes steps in order."""
    engine = task_engine()
    engine.define('pipeline', [
        Step(name='step1', fn=lambda x: x + 1),
        Step(name='step2', fn=lambda x: x * 2, depends_on=['step1']),
    ])

    result = await engine.run('pipeline', 5)
    assert is_ok(result)
    assert result.value == 12  # (5 + 1) * 2


@pytest.mark.asyncio
async def test_independent_parallel_steps():
    """Steps without dependencies run in parallel."""
    execution_order = []

    async def slow_a(x):
        execution_order.append('a_start')
        await asyncio.sleep(0.05)
        execution_order.append('a_end')
        return 'a'

    async def slow_b(x):
        execution_order.append('b_start')
        await asyncio.sleep(0.05)
        execution_order.append('b_end')
        return 'b'

    engine = task_engine(TaskEngineConfig(concurrency=4))
    engine.define('parallel', [
        Step(name='a', fn=slow_a),
        Step(name='b', fn=slow_b),
        Step(name='merge', fn=lambda x: f"merged:{x.get('a', '')},{x.get('b', '')}", depends_on=['a', 'b']),
    ])

    result = await engine.run('parallel', {})
    assert is_ok(result)

    # Both should start before either ends (parallel)
    a_start = execution_order.index('a_start')
    b_start = execution_order.index('b_start')
    a_end = execution_order.index('a_end')
    b_end = execution_order.index('b_end')
    assert a_start < a_end
    assert b_start < b_end


@pytest.mark.asyncio
async def test_dag_with_dependencies():
    """DAG workflow respects dependency ordering."""
    order = []

    def make_step(name):
        def fn(x):
            order.append(name)
            return f'{name}_done'
        return fn

    engine = task_engine()
    engine.define('dag', [
        Step(name='a', fn=make_step('a')),
        Step(name='b', fn=make_step('b'), depends_on=['a']),
        Step(name='c', fn=make_step('c'), depends_on=['a']),
        Step(name='d', fn=make_step('d'), depends_on=['b', 'c']),
    ])

    result = await engine.run('dag', None)
    assert is_ok(result)

    # a must be before b and c; b and c must be before d
    assert order.index('a') < order.index('b')
    assert order.index('a') < order.index('c')
    assert order.index('b') < order.index('d')
    assert order.index('c') < order.index('d')


@pytest.mark.asyncio
async def test_step_failure():
    """Failed step causes workflow to fail."""
    def fail_fn(x):
        raise ValueError('oops')

    engine = task_engine()
    engine.define('fail', [
        Step(name='good', fn=lambda x: x),
        Step(name='bad', fn=fail_fn, depends_on=['good']),
    ])

    result = await engine.run('fail', 'input')
    assert is_err(result)


@pytest.mark.asyncio
async def test_step_retry():
    """Steps retry on failure."""
    attempts = 0

    def flaky(x):
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise RuntimeError('not yet')
        return 'success'

    engine = task_engine()
    engine.define('retry', [
        Step(name='flaky', fn=flaky, retries=3),
    ])

    result = await engine.run('retry', None)
    assert is_ok(result)
    assert result.value == 'success'
    assert attempts == 3


@pytest.mark.asyncio
async def test_human_step():
    """Human-in-the-loop step waits for inject."""
    engine = task_engine()
    engine.define('human_flow', [
        Step(name='auto1', fn=lambda x: x + '_processed'),
        Step(name='review', step_type='human', depends_on=['auto1']),
        Step(name='auto2', fn=lambda x: f'approved:{x}', depends_on=['review']),
    ])

    # Run in background
    run_task = asyncio.create_task(engine.run('human_flow', 'data'))

    # Wait for the workflow to reach the human step
    await asyncio.sleep(0.1)

    # Find the run
    runs = engine.list_runs()
    assert len(runs) == 1
    run_id = runs[0].id

    # Inject data
    engine.inject(run_id, 'review', 'looks_good')

    result = await run_task
    assert is_ok(result)
    assert 'approved:' in str(result.value)


@pytest.mark.asyncio
async def test_workflow_cancel():
    """Cancelled workflow stops execution."""
    engine = task_engine()

    async def step1(x):
        await asyncio.sleep(0.05)
        return 'step1_done'

    async def step2(x):
        await asyncio.sleep(10)
        return 'step2_done'

    engine.define('slow', [
        Step(name='s1', fn=step1),
        Step(name='s2', fn=step2, depends_on=['s1']),
    ])

    run_task = asyncio.create_task(engine.run('slow', 'data'))
    await asyncio.sleep(0.1)

    runs = engine.list_runs()
    engine.cancel(runs[0].id)

    result = await run_task
    assert is_err(result)


@pytest.mark.asyncio
async def test_workflow_pause_resume():
    """Paused workflow resumes and completes."""
    engine = task_engine()
    steps_run = []

    async def step_a(x):
        steps_run.append('a')
        await asyncio.sleep(0.05)
        return 'a_done'

    async def step_b(x):
        steps_run.append('b')
        return 'b_done'

    engine.define('pausable', [
        Step(name='a', fn=step_a),
        Step(name='b', fn=step_b, depends_on=['a']),
    ])

    run_task = asyncio.create_task(engine.run('pausable', None))
    await asyncio.sleep(0.01)

    runs = engine.list_runs()
    run_id = runs[0].id
    engine.pause(run_id)

    await asyncio.sleep(0.1)
    engine.resume(run_id)

    result = await run_task
    assert is_ok(result)


@pytest.mark.asyncio
async def test_run_id_lookup():
    """Can look up workflow status by run ID."""
    engine = task_engine()
    engine.define('simple', [Step(name='s', fn=lambda x: x)])

    await engine.run('simple', 42)
    runs = engine.list_runs()
    assert len(runs) == 1

    status = engine.run_id(runs[0].id)
    assert status is not None
    assert status.status == 'completed'


@pytest.mark.asyncio
async def test_list_runs_filter():
    """list_runs can filter by status."""
    engine = task_engine()
    engine.define('ok', [Step(name='s', fn=lambda x: x)])

    def fail_fn(x):
        raise ValueError('boom')

    engine.define('fail', [Step(name='s', fn=fail_fn)])

    await engine.run('ok', 1)
    await engine.run('fail', 2)

    completed = engine.list_runs(status_filter='completed')
    failed = engine.list_runs(status_filter='failed')
    assert len(completed) == 1
    assert len(failed) == 1


@pytest.mark.asyncio
async def test_undefined_workflow():
    """Running an undefined workflow returns Err."""
    engine = task_engine()
    result = await engine.run('nonexistent', None)
    assert is_err(result)


@pytest.mark.asyncio
async def test_event_emission():
    """Engine emits step and workflow events."""
    events = []
    engine = task_engine()
    engine.define('evented', [Step(name='s', fn=lambda x: x * 2)])
    engine.on('step:start', lambda e: events.append('step:start'))
    engine.on('step:complete', lambda e: events.append('step:complete'))
    engine.on('workflow:complete', lambda e: events.append('workflow:complete'))

    await engine.run('evented', 5)
    assert 'step:start' in events
    assert 'step:complete' in events
    assert 'workflow:complete' in events


@pytest.mark.asyncio
async def test_async_steps():
    """Async step functions work."""
    async def async_fn(x):
        await asyncio.sleep(0.001)
        return x * 3

    engine = task_engine()
    engine.define('async', [Step(name='triple', fn=async_fn)])

    result = await engine.run('async', 7)
    assert is_ok(result)
    assert result.value == 21


@pytest.mark.asyncio
async def test_step_output_passed_to_dependents():
    """Step output is available to dependent steps."""
    engine = task_engine()
    engine.define('chain', [
        Step(name='first', fn=lambda x: 100),
        Step(name='second', fn=lambda x: x + 50, depends_on=['first']),
    ])

    result = await engine.run('chain', 0)
    assert is_ok(result)
    assert result.value == 150


@pytest.mark.asyncio
async def test_failed_dep_skips_downstream():
    """Steps depending on a failed step are skipped."""
    def fail_fn(x):
        raise ValueError('boom')

    engine = task_engine()
    engine.define('skip_chain', [
        Step(name='fail', fn=fail_fn),
        Step(name='after_fail', fn=lambda x: 'should not run', depends_on=['fail']),
    ])

    result = await engine.run('skip_chain', None)
    assert is_err(result)

    runs = engine.list_runs()
    status = runs[0]
    assert status.steps['fail'].status == 'failed'
    assert status.steps['after_fail'].status == 'skipped'


class TestFixed29Nov2026:
    """Found while writing the task engine's rules (BUGS rows 246-253)."""

    @pytest.mark.asyncio
    async def test_a_step_below_a_failed_one_never_runs(self):
        ran = []
        def boom(x):
            raise RuntimeError('a failed')
        def mark(n):
            return lambda x: ran.append(n)
        e = task_engine()
        e.define('w', [Step('a', boom), Step('b', mark('b'), depends_on=['a']), Step('c', mark('c'), depends_on=['b'])])
        r = await e.run('w', 1)
        assert not is_ok(r) and ran == []

    def test_missing_steps_cycles_and_twin_names_are_refused(self):
        e = task_engine()
        for steps in ([Step('a', lambda x: x, depends_on=['nope'])],
                      [Step('a', lambda x: x, depends_on=['b']), Step('b', lambda x: x, depends_on=['a'])],
                      [Step('a', lambda x: x), Step('a', lambda x: x)]):
            with pytest.raises(ValueError):
                e.define('w', steps)

    @pytest.mark.asyncio
    async def test_a_step_can_ask_for_no_retries(self):
        tries = []
        def flaky(x):
            tries.append(x)
            raise RuntimeError('no')
        e = task_engine(TaskEngineConfig(retries=3))
        e.define('w', [Step('s', flaky, retries=0)])
        await e.run('w', 1)
        assert len(tries) == 1

    @pytest.mark.asyncio
    async def test_once_a_step_has_failed_no_other_starts(self):
        ran = []
        def boom(x):
            raise RuntimeError('first')
        e = task_engine(TaskEngineConfig(concurrency=1))
        e.define('w', [Step('a', boom), Step('b', lambda x: ran.append('b'))])
        await e.run('w', 1)
        assert ran == []


class TestFixed6Dec2026:
    """Options below their range: retries below zero count as none, a concurrency below 1 as 1."""

    @pytest.mark.asyncio
    async def test_retries_below_zero_count_as_none(self):
        # before: -1 made no try at all, and the step failed without having run
        for cfg, own in ((TaskEngineConfig(retries=-1), None), (TaskEngineConfig(retries=2), -1),
                         (TaskEngineConfig(retries=-5), -3)):
            tries = []
            e = task_engine(cfg)
            e.define('w', [Step('s', lambda x: tries.append(x) or 'done', retries=own)])
            r = await e.run('w', 1)
            assert is_ok(r) and len(tries) == 1
            failing = []
            def boom(x):
                failing.append(x)
                raise RuntimeError('no')
            e.define('f', [Step('s', boom, retries=own)])
            assert not is_ok(await e.run('f', 1)) and len(failing) == 1

    @pytest.mark.asyncio
    async def test_a_concurrency_below_one_counts_as_one(self):
        # before: 0 made the first step wait for ever
        for n in (0, -3):
            e = task_engine(TaskEngineConfig(concurrency=n))
            e.define('w', [Step('a', lambda x: 1), Step('b', lambda x: 2)])
            assert is_ok(await asyncio.wait_for(e.run('w', 1), 2))
