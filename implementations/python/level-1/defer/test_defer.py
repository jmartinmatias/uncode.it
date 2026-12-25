"""
Tests for defer primitive.
"""

import pytest
import asyncio
import time
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import defer, defer_with_value, DeferCancelledError, DeferredResult


class TestDefer:
    """Tests for defer."""

    @pytest.mark.asyncio
    async def test_should_execute_fn_after_delay(self):
        """Should call fn and resolve promise with its return value."""
        deferred = defer(lambda: 42, delay_ms=10)
        result = await deferred.promise
        assert result == 42

    @pytest.mark.asyncio
    async def test_should_resolve_with_fn_return_value(self):
        """Promise should resolve with whatever fn returns."""
        deferred = defer(lambda: {'hello': 'world'})
        result = await deferred.promise
        assert result == {'hello': 'world'}

    @pytest.mark.asyncio
    async def test_should_defer_by_default_zero_ms(self):
        """Default delay of 0 should defer to next tick (not synchronous)."""
        called_at = []
        start = time.monotonic()

        deferred = defer(lambda: called_at.append(time.monotonic() - start))

        # Coroutine not run yet before awaiting
        assert called_at == []

        await deferred.promise
        assert len(called_at) == 1  # Called once

    @pytest.mark.asyncio
    async def test_should_wait_for_specified_delay(self):
        """Should wait approximately delay_ms before executing."""
        start = time.monotonic()
        deferred = defer(lambda: None, delay_ms=50)
        await deferred.promise
        elapsed = time.monotonic() - start

        assert elapsed >= 0.04  # At least ~50ms

    @pytest.mark.asyncio
    async def test_should_reject_with_cancelled_error_when_cancelled(self):
        """Should raise DeferCancelledError when cancelled before execution."""
        deferred = defer(lambda: 42, delay_ms=100)
        deferred.cancel()

        with pytest.raises(DeferCancelledError):
            await deferred.promise

    @pytest.mark.asyncio
    async def test_should_not_call_fn_if_cancelled(self):
        """fn should never be called if cancelled."""
        called = [False]

        def fn():
            called[0] = True
            return 42

        deferred = defer(fn, delay_ms=100)
        deferred.cancel()

        try:
            await deferred.promise
        except DeferCancelledError:
            pass

        assert not called[0]

    @pytest.mark.asyncio
    async def test_cancel_after_execution_should_be_safe(self):
        """Cancelling after fn has already run should be harmless."""
        deferred = defer(lambda: 99)
        result = await deferred.promise  # fn already ran
        deferred.cancel()               # Too late — should not error
        assert result == 99

    @pytest.mark.asyncio
    async def test_should_reject_with_fn_error(self):
        """Should reject promise with fn's exception if fn throws."""
        def failing_fn():
            raise ValueError("fn error")

        deferred = defer(failing_fn, delay_ms=5)

        with pytest.raises(ValueError, match="fn error"):
            await deferred.promise

    @pytest.mark.asyncio
    async def test_should_call_fn_exactly_once(self):
        """fn should be called exactly once."""
        call_count = [0]

        def fn():
            call_count[0] += 1
            return call_count[0]

        deferred = defer(fn, delay_ms=5)
        await deferred.promise
        assert call_count[0] == 1

    @pytest.mark.asyncio
    async def test_multiple_defers_should_be_independent(self):
        """Each defer() call gets its own independent timer and cancel."""
        d1 = defer(lambda: 1, delay_ms=20)
        d2 = defer(lambda: 2, delay_ms=20)
        d2.cancel()

        r1 = await d1.promise
        with pytest.raises(DeferCancelledError):
            await d2.promise

        assert r1 == 1

    def test_should_return_deferred_result_namedtuple(self):
        """defer() should return a DeferredResult with .promise and .cancel."""
        deferred = defer(lambda: None)
        assert isinstance(deferred, DeferredResult)
        assert callable(deferred.cancel)
        # Clean up the coroutine
        deferred.promise.close()


class TestDeferWithValue:
    """Tests for defer_with_value convenience function."""

    @pytest.mark.asyncio
    async def test_should_call_fn_with_value(self):
        """Should pass value to fn when executing."""
        deferred = defer_with_value(lambda x: x * 2, 21, delay_ms=5)
        result = await deferred.promise
        assert result == 42

    @pytest.mark.asyncio
    async def test_should_support_cancel(self):
        """defer_with_value should also support cancellation."""
        deferred = defer_with_value(lambda x: x, 99, delay_ms=100)
        deferred.cancel()

        with pytest.raises(DeferCancelledError):
            await deferred.promise


class TestProvedRules:
    """Rules proved in Lean (defer section of proofs/lean/Uncode/Level1.lean)."""

    @pytest.mark.asyncio
    async def test_spec_s11_runs_exactly_once_however_often_it_is_awaited(self):
        runs = []
        d = defer(lambda: runs.append(1) or 7, delay_ms=5)
        assert await d.promise == 7
        assert await d.promise == 7
        d.cancel()
        d.cancel()
        await asyncio.sleep(0.02)
        assert runs == [1]
        assert await d.promise == 7

    @pytest.mark.asyncio
    async def test_spec_s12_cancel_settles_at_once_not_after_the_delay(self):
        start = time.monotonic()
        d = defer(lambda: 1, delay_ms=3000)
        d.cancel()
        with pytest.raises(DeferCancelledError):
            await d.promise
        assert time.monotonic() - start < 1.5  # Changed 29 Nov 2026: a wall-clock limit failed on a busy machine (was 300 ms and 0.1 s)

    @pytest.mark.asyncio
    async def test_spec_s13_a_delay_of_zero_can_still_be_cancelled(self):
        ran = []
        d = defer(lambda: ran.append(1))
        d.cancel()
        await asyncio.sleep(0.01)
        assert ran == []
        with pytest.raises(DeferCancelledError):
            await d.promise

    @pytest.mark.asyncio
    async def test_spec_s14_a_delay_that_is_no_number_or_below_zero_counts_as_zero(self):
        order = []
        for bad in (float("nan"), -50, "soon", None):
            defer(lambda: order.append("deferred"), delay_ms=bad)
        order.append("sync")
        await asyncio.sleep(0.02)
        assert order == ["sync"] + ["deferred"] * 4

    @pytest.mark.asyncio
    async def test_spec_s15_an_infinite_delay_never_runs_and_can_be_cancelled(self):
        ran = []
        d = defer(lambda: ran.append(1), delay_ms=float("inf"))
        await asyncio.sleep(0.02)
        d.cancel()
        with pytest.raises(DeferCancelledError):
            await d.promise
        assert ran == []

    @pytest.mark.asyncio
    async def test_spec_s16_a_cancel_that_nobody_awaits_is_not_logged_as_an_error(self):
        import gc

        problems = []
        loop = asyncio.get_running_loop()
        loop.set_exception_handler(lambda _loop, context: problems.append(context))
        d = defer(lambda: 1, delay_ms=100)
        d.cancel()
        del d
        gc.collect()
        await asyncio.sleep(0.01)
        loop.set_exception_handler(None)
        assert problems == []

    @pytest.mark.asyncio
    async def test_spec_s17_runs_without_being_awaited_and_the_delay_counts_from_the_call(self):
        # Until 24 Nov 2026 nothing happened until the promise was awaited, and the delay
        # started only then.
        order = []
        defer(lambda: order.append("deferred"))
        order.append("sync")
        await asyncio.sleep(0.02)
        assert order == ["sync", "deferred"]

        # It ran before anyone awaited it: the 60 ms timer comes due before the 80 ms one, whatever
        # the load. Changed 29 Nov 2026: a wall-clock limit failed on a busy machine (it timed the await).
        ran = []
        d = defer(lambda: ran.append(1) or 42, delay_ms=60)
        await asyncio.sleep(0.08)
        assert ran == [1]
        assert await d.promise == 42

    @pytest.mark.asyncio
    async def test_spec_s18_a_function_that_returns_something_to_wait_for_is_waited_for(self):
        async def work():
            await asyncio.sleep(0.005)
            return 7

        async def bad():
            raise ValueError("boom")

        assert await defer(work).promise == 7
        assert await defer(lambda: work()).promise == 7
        with pytest.raises(ValueError, match="boom"):
            await defer(bad).promise

    # The next six were found on 25 Dec 2026 beside the comparison with the Lean definition
    # (scripts/defer_diff.py) and failed before the fix of that day, the last one on Python 3.12 and older.
    @pytest.mark.asyncio
    async def test_spec_s8_a_cancel_while_the_work_runs_changes_nothing(self):
        steps, go_on = [], asyncio.Event()

        async def work():
            steps.append("begun")
            await go_on.wait()
            steps.append("done")
            return 7

        d = defer(work)
        while not steps:
            await asyncio.sleep(0)
        d.cancel()  # too late: the work has begun, and it goes on to its end
        go_on.set()
        assert await d.promise == 7
        assert steps == ["begun", "done"]

    @pytest.mark.asyncio
    async def test_spec_s8_work_that_cancels_itself_still_gives_its_value(self):
        problems = []
        loop = asyncio.get_running_loop()
        loop.set_exception_handler(lambda _loop, context: problems.append(context))

        def work():
            d.cancel()
            return 7

        d = defer(work)
        assert await d.promise == 7
        loop.set_exception_handler(None)
        assert problems == []

    @pytest.mark.asyncio
    async def test_spec_s17_a_waiter_that_gives_up_does_not_stop_the_work(self):
        # Awaiting is not cancelling: with a waiter gone, the work still runs, once, and everyone
        # else gets its value.
        ran = []
        d = defer(lambda: ran.append(1) or 7, delay_ms=20)
        gone, stays = asyncio.ensure_future(_await(d.promise)), asyncio.ensure_future(_await(d.promise))
        await asyncio.sleep(0)
        gone.cancel()
        assert await stays == 7
        assert await d.promise == 7
        assert ran == [1]
        assert gone.cancelled()

    @pytest.mark.asyncio
    async def test_spec_s5_work_that_raises_cancelled_error_does_not_leave_the_promise_open(self):
        # asyncio.CancelledError is a BaseException: what `result()` of a cancelled task raises.
        async def nothing():
            pass

        task = asyncio.ensure_future(nothing())
        task.cancel()
        await asyncio.wait([task])
        d = defer(task.result)
        waiter = asyncio.ensure_future(_await(d.promise))
        await asyncio.sleep(0.02)
        assert waiter.done()
        with pytest.raises(asyncio.CancelledError):
            await waiter

    @pytest.mark.asyncio
    async def test_spec_s5_an_error_outside_exception_comes_out_too(self):
        # What `pytest.fail` and `pytest.skip` raise is a BaseException as well, and no Exception.
        class Stop(BaseException):
            pass

        stop = Stop()

        def work():
            raise stop

        d = defer(work)
        waiter = asyncio.ensure_future(_await(d.promise))
        await asyncio.sleep(0.02)
        assert waiter.done()
        assert waiter.exception() is stop

    @pytest.mark.asyncio
    async def test_spec_s5_work_that_raises_stop_iteration_does_not_leave_the_promise_open(self):
        # `next` on an empty iterator. Nothing awaited can raise StopIteration, so it comes out as the
        # cause of a RuntimeError. Before Python 3.13 the promise never settled.
        d = defer(lambda: next(iter([])))
        waiter = asyncio.ensure_future(_await(d.promise))
        await asyncio.sleep(0.02)
        assert waiter.done()
        with pytest.raises(RuntimeError) as told:
            await waiter
        assert isinstance(told.value.__cause__, StopIteration)

    def test_spec_s19_outside_a_running_loop_it_starts_at_the_first_await(self):
        ran = []
        d = defer(lambda: ran.append(1) or "late", delay_ms=1)
        assert ran == []
        assert asyncio.run(_await(d.promise)) == "late"
        cancelled = defer(lambda: 1)
        cancelled.cancel()
        with pytest.raises(DeferCancelledError):
            asyncio.run(_await(cancelled.promise))

    @pytest.mark.asyncio
    async def test_a_waiter_that_gives_up_does_not_stop_the_work(self):
        # SPEC: "fn runs whether or not anybody awaits the promise"; "awaited any number of times".
        ran = []
        d = defer(lambda: ran.append(1) or "value", delay_ms=60)
        with pytest.raises(asyncio.TimeoutError):
            await asyncio.wait_for(d.promise, 0.01)
        assert await asyncio.wait_for(d.promise, 1) == "value"
        assert ran == [1]

    @pytest.mark.asyncio
    async def test_a_cancel_while_async_work_runs_changes_nothing(self):
        # SPEC: "Cancelled" is reported only when fn did not run.
        log = []

        async def work():
            log.append("start")
            await asyncio.sleep(0.04)
            log.append("end")
            return 7

        d = defer(work)
        while not log:
            await asyncio.sleep(0.001)
        d.cancel()
        assert await d.promise == 7
        assert log == ["start", "end"]

    @pytest.mark.asyncio
    async def test_a_cancel_from_inside_fn_changes_nothing(self):
        d = defer(lambda: d.cancel() or "ran")
        assert await asyncio.wait_for(d.promise, 1) == "ran"

    @pytest.mark.asyncio
    async def test_a_cancellation_that_fn_raises_settles_the_promise(self):
        # Reading a cancelled future raises CancelledError, which is no Exception in Python.
        gone = asyncio.get_running_loop().create_future()
        gone.cancel()
        d = defer(gone.result)
        done, _ = await asyncio.wait({asyncio.ensure_future(_await(d.promise))}, timeout=0.5)
        assert done and done.pop().cancelled()


async def _await(promise):
    return await promise
