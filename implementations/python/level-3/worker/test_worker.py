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


class TestProvedRules:
    """Rules proved in Lean (proofs/lean/Uncode/Level3.lean, worker).

    The rules are proved on a model; these tests check this code against them.
    """

    @staticmethod
    async def _within(aw, seconds):
        try:
            return await asyncio.wait_for(aw, seconds)
        except asyncio.TimeoutError:
            return 'HUNG'

    @pytest.mark.asyncio
    async def test_never_over_the_limit_and_every_task_counted_once(self):
        # worker_never_over_the_limit, worker_every_task_is_in_one_place,
        # worker_counts_never_exceed_submitted
        running = [0]
        peak = [0]

        async def task(t):
            running[0] += 1
            peak[0] = max(peak[0], running[0])
            await asyncio.sleep(0.003)
            running[0] -= 1
            if t % 3 == 0:
                raise RuntimeError('no')
            return t

        w = worker(task, concurrency=3, retries=1)
        w.start()
        answers = await asyncio.gather(*[w.submit(i) for i in range(30)])
        m = w.metrics()
        oks = sum(1 for r in answers if isinstance(r, Ok))
        assert 2 <= peak[0] <= 3
        assert len(answers) == 30 and oks == 20
        assert m['completed'] == oks and m['failed'] == 30 - oks and m['pending'] == 0
        await w.stop()

    @pytest.mark.asyncio
    async def test_tasks_begin_in_the_order_submitted(self):
        # worker_first_in_first_begun
        begun = []

        async def task(t):
            begun.append(t)
            await asyncio.sleep(0.001)
            return t

        w = worker(task, concurrency=2)
        pending = [asyncio.ensure_future(w.submit(t)) for t in (5, 3, 9, 1, 7)]
        await asyncio.sleep(0.01)
        w.start()
        await asyncio.gather(*pending)
        assert begun == [5, 3, 9, 1, 7]
        await w.stop()

    @pytest.mark.asyncio
    async def test_stop_finishes_what_runs_and_turns_away_what_waits(self):
        # worker_nothing_begins_unless_running, worker_stopped_means_nothing_left,
        # worker_stop_waits_for_the_last_task
        begun = []
        finished = []

        async def task(t):
            begun.append(t)
            await asyncio.sleep(0.03)
            finished.append(t)
            return t

        w = worker(task, concurrency=2)
        w.start()
        pending = [asyncio.ensure_future(w.submit(t)) for t in (1, 2, 3, 4)]
        await asyncio.sleep(0.005)
        stopping = asyncio.ensure_future(w.stop())
        await asyncio.sleep(0)
        assert w.status() == 'stopping'
        await stopping
        results = await asyncio.gather(*pending)
        assert w.status() == 'stopped'
        assert begun == [1, 2] and finished == [1, 2]
        assert [isinstance(r, Ok) for r in results] == [True, True, False, False]
        assert w.metrics()['pending'] == 0

    @pytest.mark.asyncio
    async def test_a_stopped_worker_starts_again(self):
        # worker_restarts_after_stop
        w = worker(double)
        w.start()
        await w.stop()
        w.start()
        assert w.status() == 'running'
        assert isinstance(await w.submit(2), Ok)
        await w.stop()

    @pytest.mark.asyncio
    async def test_a_killed_worker_does_not_start_again(self):
        # worker_killed_is_final. SPEC: "Worker can be restarted after stop (not after kill)".
        ran = []

        async def task(t):
            ran.append(t)
            return t

        w = worker(task)
        w.start()
        w.kill()
        w.start()
        assert w.status() == 'stopped'
        r = await self._within(w.submit(1), 0.2)
        assert isinstance(r, Err) and ran == []

    @pytest.mark.asyncio
    async def test_kill_answers_the_running_task_and_counts_nothing_afterwards(self):
        # worker_killed_is_final
        w = worker(slow)
        w.start()
        p = asyncio.ensure_future(w.submit(1))
        q = asyncio.ensure_future(w.submit(2))
        await asyncio.sleep(0.005)
        w.kill()
        assert isinstance(await self._within(p, 0.05), Err)
        assert isinstance(await self._within(q, 0.05), Err)
        await asyncio.sleep(0.1)
        m = w.metrics()
        assert m['completed'] == 0 and m['failed'] == 0 and w.status() == 'stopped'

    @pytest.mark.asyncio
    async def test_kill_while_stopping_tells_stop_and_says_stopped_once(self):
        stops = []
        w = worker(slow)
        w.on('worker:stop', lambda *a: stops.append(1))
        w.start()
        p = asyncio.ensure_future(w.submit(1))
        await asyncio.sleep(0.005)
        stopping = asyncio.ensure_future(w.stop())
        await asyncio.sleep(0.005)
        w.kill()
        assert await self._within(stopping, 0.3) is None
        assert stops == [1]
        assert isinstance(await self._within(p, 0.05), Err)
        w.start()
        assert w.status() == 'stopped'

    @pytest.mark.asyncio
    async def test_stopping_a_worker_never_started_turns_away_what_waits(self):
        w = worker(identity)
        p = asyncio.ensure_future(w.submit(1))
        await asyncio.sleep(0.005)
        assert await self._within(w.stop(), 0.3) is None
        assert w.status() == 'stopped'
        assert isinstance(await self._within(p, 0.05), Err)

    @pytest.mark.asyncio
    async def test_a_bad_limit_runs_one_task_at_a_time(self):
        for limit in (0, -2, float('nan'), 1.9):
            running = [0]
            peak = [0]

            async def task(t):
                running[0] += 1
                peak[0] = max(peak[0], running[0])
                await asyncio.sleep(0.002)
                running[0] -= 1
                return t

            w = worker(task, concurrency=limit)
            w.start()
            got = await self._within(asyncio.gather(w.submit(1), w.submit(2), w.submit(3)), 1)
            assert got != 'HUNG' and peak[0] == 1, limit
            await w.stop()

    @pytest.mark.asyncio
    async def test_a_callback_or_listener_that_fails_does_not_lose_the_task(self):
        def boom(*_):
            raise RuntimeError('boom')

        w = worker(double, on_progress=boom)
        w.on('task:complete', boom)
        w.start()
        a = await self._within(w.submit(1), 0.3)
        b = await self._within(w.submit(2), 0.3)
        assert isinstance(a, Ok) and isinstance(b, Ok)
        assert w.metrics()['completed'] == 2
        await w.stop()

    @pytest.mark.asyncio
    async def test_a_task_is_tried_between_once_and_retries_plus_one_times(self):
        # worker_task_attempts. A negative retries setting still means one attempt.
        for retries, expected in ((-1, 1), (0, 1), (1, 2), (3, 4)):
            calls = []

            async def task(t):
                calls.append(t)
                raise RuntimeError('always')

            w = worker(task, retries=retries)
            w.start()
            r = await w.submit(1)
            assert isinstance(r, Err) and len(calls) == expected, retries
            await w.stop()

    @pytest.mark.asyncio
    async def test_a_plain_function_that_hands_back_async_work_is_waited_for(self):
        w = worker(lambda t: double(t))
        w.start()
        r = await self._within(w.submit(4), 1)
        assert isinstance(r, Ok) and r.value == 8
        await w.stop()

    @pytest.mark.asyncio
    async def test_in_whatever_order_the_calls_come_everyone_is_answered_in_the_end(self):
        # worker_everyone_is_answered_in_the_end, worker_stop_always_ends: start, stop, kill and
        # submit in any order, and at the end nobody is left waiting.
        import random
        for seed in range(1, 41):
            rng = random.Random(seed)

            async def task(t, rng=rng):
                await asyncio.sleep(rng.randrange(4) / 1000)
                if t % 5 == 0:
                    raise RuntimeError('no')
                return t

            w = worker(task, concurrency=1 + rng.randrange(3))
            waiting = []
            for i in range(14):
                op = rng.randrange(10)
                if op < 5:
                    waiting.append(asyncio.ensure_future(w.submit(i)))
                elif op < 7:
                    w.start()
                elif op < 9:
                    waiting.append(asyncio.ensure_future(w.stop()))
                elif seed % 4 == 0:
                    w.kill()
                if rng.randrange(3) == 0:
                    await asyncio.sleep(rng.randrange(5) / 1000)
            waiting.append(asyncio.ensure_future(w.stop()))
            got = await self._within(asyncio.gather(*waiting), 3)
            assert got != 'HUNG', seed
            assert w.status() == 'stopped' and w.metrics()['pending'] == 0, seed

    # worker_stop_disturbs_nothing_running is the code's side of "stop finishes what runs" above;
    # worker_a_limit_of_zero_runs_nothing is why a bad limit runs one task at a time.
