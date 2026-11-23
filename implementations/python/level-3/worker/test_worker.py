"""
Test suite for worker primitive — Level 3.

Covers: submit, stop (graceful), kill (immediate), concurrency limit,
retry on failure, timeout, metrics, events, submit before start.
"""

import pytest
import asyncio
import sys
import os
import time
import importlib.util

# Load __init__.py by file path to avoid naming conflicts
_HERE = os.path.dirname(os.path.abspath(__file__))
_INIT_PATH = os.path.join(_HERE, '__init__.py')
_SPEC = importlib.util.spec_from_file_location('worker_l3', _INIT_PATH)
_worker_mod = importlib.util.module_from_spec(_SPEC)
sys.modules['worker_l3'] = _worker_mod
_SPEC.loader.exec_module(_worker_mod)

worker = _worker_mod.worker
Worker = _worker_mod.Worker
Ok = _worker_mod.Ok
Err = _worker_mod.Err
ok = _worker_mod.ok
err = _worker_mod.err


# ─── Helpers ───────────────────────────────────────────────────────────────────

async def identity(task):
    """Simple task: return task unchanged."""
    return task


async def double(task):
    """Simple task: double the input."""
    return task * 2


async def slow(task, delay_s=0.05):
    """Slow task with configurable delay."""
    await asyncio.sleep(delay_s)
    return task


async def failing(task):
    """Task that always fails."""
    raise ValueError('task failed')


# ─── Tests ─────────────────────────────────────────────────────────────────────

class TestWorkerBasic:
    """Test basic submit and processing."""

    @pytest.mark.asyncio
    async def test_submit_processes_task_and_returns_ok(self):
        w = worker(double)
        w.start()
        result = await w.submit(5)
        await w.stop()
        assert isinstance(result, Ok)
        assert result.value == 10

    @pytest.mark.asyncio
    async def test_submit_before_start_queues_and_processes_when_started(self):
        w = worker(identity)
        submit_task = asyncio.ensure_future(w.submit(42))
        await asyncio.sleep(0)  # yield so the future is created
        w.start()
        result = await submit_task
        await w.stop()
        assert isinstance(result, Ok)
        assert result.value == 42

    @pytest.mark.asyncio
    async def test_multiple_tasks_processed(self):
        results = []
        async def collect(task):
            results.append(task)
            return task

        w = worker(collect)
        w.start()
        await asyncio.gather(w.submit(1), w.submit(2), w.submit(3))
        await w.stop()
        assert sorted(results) == [1, 2, 3]

    @pytest.mark.asyncio
    async def test_task_error_returns_err(self):
        w = worker(failing)
        w.start()
        result = await w.submit(None)
        await w.stop()
        assert isinstance(result, Err)


class TestWorkerStatus:
    """Test worker status lifecycle."""

    def test_status_is_idle_before_start(self):
        w = worker(identity)
        assert w.status() == 'idle'

    @pytest.mark.asyncio
    async def test_status_is_running_after_start(self):
        w = worker(identity)
        w.start()
        assert w.status() == 'running'
        await w.stop()

    @pytest.mark.asyncio
    async def test_status_is_stopped_after_stop(self):
        w = worker(identity)
        w.start()
        await w.stop()
        assert w.status() == 'stopped'

    @pytest.mark.asyncio
    async def test_status_is_stopped_after_kill(self):
        w = worker(identity)
        w.start()
        w.kill()
        assert w.status() == 'stopped'


class TestWorkerStop:
    """Test graceful stop behaviour."""

    @pytest.mark.asyncio
    async def test_stop_finishes_current_task_before_stopping(self):
        completed = []

        async def task(x):
            await asyncio.sleep(0.03)
            completed.append(x)
            return x

        w = worker(task)
        w.start()
        asyncio.ensure_future(w.submit(1))
        await asyncio.sleep(0.005)  # let task start
        await w.stop()
        assert 1 in completed

    @pytest.mark.asyncio
    async def test_stop_rejects_queued_tasks_with_err(self):
        async def slow_task(x):
            await asyncio.sleep(0.1)
            return x

        w = worker(slow_task, concurrency=1)
        w.start()
        asyncio.ensure_future(w.submit(1))   # will occupy the single worker
        await asyncio.sleep(0.005)           # let it start
        queued_future = asyncio.ensure_future(w.submit(2))
        stop_task = asyncio.ensure_future(w.stop())
        result = await queued_future
        await stop_task
        assert isinstance(result, Err)

    @pytest.mark.asyncio
    async def test_stop_on_stopped_worker_returns_immediately(self):
        w = worker(identity)
        w.start()
        await w.stop()
        # Should not hang
        await asyncio.wait_for(w.stop(), timeout=1.0)
        assert w.status() == 'stopped'


class TestWorkerKill:
    """Test immediate kill behaviour."""

    @pytest.mark.asyncio
    async def test_kill_rejects_all_queued_tasks(self):
        async def slow_task(x):
            await asyncio.sleep(0.5)
            return x

        w = worker(slow_task, concurrency=1)
        w.start()
        asyncio.ensure_future(w.submit(1))
        await asyncio.sleep(0.005)
        q1 = asyncio.ensure_future(w.submit(2))
        q2 = asyncio.ensure_future(w.submit(3))
        w.kill()
        r1, r2 = await asyncio.gather(q1, q2, return_exceptions=True)
        assert isinstance(r1, Err)
        assert isinstance(r2, Err)


class TestWorkerConcurrency:
    """Test concurrency limiting."""

    @pytest.mark.asyncio
    async def test_concurrency_limits_simultaneous_tasks(self):
        active = []
        max_active = []

        async def task(x):
            active.append(x)
            max_active.append(len(active))
            await asyncio.sleep(0.03)
            active.remove(x)
            return x

        w = worker(task, concurrency=2)
        w.start()
        await asyncio.gather(*[w.submit(i) for i in range(6)])
        await w.stop()
        assert max(max_active) == 2

    @pytest.mark.asyncio
    async def test_concurrency_3_runs_3_parallel(self):
        active = []
        max_active = []

        async def task(x):
            active.append(x)
            max_active.append(len(active))
            await asyncio.sleep(0.03)
            active.remove(x)
            return x

        w = worker(task, concurrency=3)
        w.start()
        await asyncio.gather(*[w.submit(i) for i in range(6)])
        await w.stop()
        assert max(max_active) == 3


class TestWorkerRetry:
    """Test retry behaviour."""

    @pytest.mark.asyncio
    async def test_retry_exhausted_returns_err(self):
        attempts = []

        async def flaky(x):
            attempts.append(x)
            raise RuntimeError('always fails')

        w = worker(flaky, retries=2)
        w.start()
        result = await w.submit('task')
        await w.stop()
        assert isinstance(result, Err)
        assert len(attempts) == 3  # 1 initial + 2 retries

    @pytest.mark.asyncio
    async def test_retry_succeeds_on_second_attempt(self):
        attempts = []

        async def flaky(x):
            attempts.append(x)
            if len(attempts) < 2:
                raise RuntimeError('not ready')
            return 'done'

        w = worker(flaky, retries=2)
        w.start()
        result = await w.submit('task')
        await w.stop()
        assert isinstance(result, Ok)
        assert result.value == 'done'
        assert len(attempts) == 2


class TestWorkerTimeout:
    """Test per-task timeout."""

    @pytest.mark.asyncio
    async def test_timeout_cancels_slow_task(self):
        async def slow_task(x):
            await asyncio.sleep(1.0)
            return x

        w = worker(slow_task, timeout_ms=30)
        w.start()
        result = await w.submit('anything')
        await w.stop()
        assert isinstance(result, Err)

    @pytest.mark.asyncio
    async def test_timeout_fast_task_completes_ok(self):
        async def fast_task(x):
            await asyncio.sleep(0.005)
            return x

        w = worker(fast_task, timeout_ms=500)
        w.start()
        result = await w.submit('fast')
        await w.stop()
        assert isinstance(result, Ok)
        assert result.value == 'fast'

    @pytest.mark.asyncio
    async def test_task_own_timeout_error_is_not_renamed(self):
        """A task that fails at once with its own TimeoutError (a socket timeout) did not hit the worker's limit."""
        async def task_with_own_timeout(x):
            raise TimeoutError('socket timed out')

        w = worker(task_with_own_timeout, timeout_ms=500)
        w.start()
        started = time.time()
        result = await w.submit('anything')
        await w.stop()
        assert isinstance(result, Err)
        assert 'socket timed out' in str(result.error) and 'Task timed out after' not in str(result.error)
        assert time.time() - started < 0.4


class TestWorkerMetrics:
    """Test metrics tracking."""

    @pytest.mark.asyncio
    async def test_metrics_track_completed(self):
        w = worker(identity)
        w.start()
        await w.submit(1)
        await w.submit(2)
        await w.submit(3)
        await w.stop()
        assert w.metrics()['completed'] == 3

    @pytest.mark.asyncio
    async def test_metrics_track_failed(self):
        w = worker(failing)
        w.start()
        await w.submit(None)
        await w.submit(None)
        await w.stop()
        assert w.metrics()['failed'] == 2

    @pytest.mark.asyncio
    async def test_metrics_avg_duration_positive(self):
        async def timed(x):
            await asyncio.sleep(0.01)
            return x

        w = worker(timed)
        w.start()
        await w.submit('x')
        await w.stop()
        assert w.metrics()['avgDuration'] >= 0


class TestWorkerEvents:
    """Test event emission."""

    @pytest.mark.asyncio
    async def test_task_start_event_fired(self):
        starts = []
        w = worker(identity)
        w.on('task:start', lambda data: starts.append(data['task']))
        w.start()
        await w.submit(1)
        await w.submit(2)
        await w.stop()
        assert len(starts) == 2

    @pytest.mark.asyncio
    async def test_task_complete_event_fired(self):
        completions = []
        w = worker(identity)
        w.on('task:complete', lambda data: completions.append(data['result']))
        w.start()
        await w.submit(42)
        await w.stop()
        assert len(completions) == 1
        assert completions[0] == 42

    @pytest.mark.asyncio
    async def test_task_error_event_fired(self):
        errors = []
        w = worker(failing)
        w.on('task:error', lambda data: errors.append(data['error']))
        w.start()
        await w.submit(None)
        await w.stop()
        assert len(errors) == 1

    @pytest.mark.asyncio
    async def test_worker_start_event_fired(self):
        started = []
        w = worker(identity)
        w.on('worker:start', lambda: started.append(True))
        w.start()
        await w.stop()
        assert started == [True]

    @pytest.mark.asyncio
    async def test_worker_stop_event_fired(self):
        stopped = []
        w = worker(identity)
        w.on('worker:stop', lambda: stopped.append(True))
        w.start()
        await w.stop()
        assert stopped == [True]

    @pytest.mark.asyncio
    async def test_unsubscribe_removes_listener(self):
        calls = []
        w = worker(identity)
        unsub = w.on('task:complete', lambda data: calls.append(data['result']))
        w.start()
        await w.submit(1)
        unsub()
        await w.submit(2)
        await w.stop()
        assert len(calls) == 1
