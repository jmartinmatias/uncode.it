"""
Tests for timeout primitive.
"""

import pytest
import asyncio
import time
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    timeout, timeout_async, TimeoutError, TimeoutOptions,
    with_timeout, timeout_with_cleanup, race_with_timeout
)


class TestTimeout:
    """Tests for timeout function."""

    def test_should_return_result_when_operation_completes_in_time(self):
        """Should return result when operation completes before timeout."""
        def fast_operation():
            time.sleep(0.1)  # 100ms
            return "completed"
        
        result = timeout(fast_operation, 500)  # 500ms timeout
        assert result == "completed"

    def test_should_timeout_when_operation_takes_too_long(self):
        """Should raise TimeoutError when operation exceeds timeout."""
        def slow_operation():
            time.sleep(1.0)  # 1000ms
            return "should not reach here"
        
        with pytest.raises(TimeoutError, match="Operation timed out after 200ms"):
            timeout(slow_operation, 200)  # 200ms timeout

    def test_should_fail_immediately_when_ms_is_zero_or_negative(self):
        """Should fail immediately when timeout is <= 0."""
        def any_operation():
            return "result"
        
        # Zero timeout
        with pytest.raises(TimeoutError, match="Immediate timeout"):
            timeout(any_operation, 0)
        
        # Negative timeout
        with pytest.raises(TimeoutError, match="Immediate timeout"):
            timeout(any_operation, -100)

    def test_should_call_cleanup_callback_on_timeout(self):
        """Should call onTimeout callback when operation times out."""
        cleanup_called = [False]  # Use list for mutable reference
        
        def cleanup():
            cleanup_called[0] = True
        
        def slow_operation():
            time.sleep(1.0)
            return "result"
        
        options = TimeoutOptions(on_timeout=cleanup)
        
        with pytest.raises(TimeoutError):
            timeout(slow_operation, 100, options)
        
        assert cleanup_called[0] is True

    def test_should_use_custom_error_message(self):
        """Should use custom error message when provided."""
        def slow_operation():
            time.sleep(1.0)
            return "result"
        
        custom_message = "Custom timeout message"
        options = TimeoutOptions(message=custom_message)
        
        with pytest.raises(TimeoutError, match=custom_message):
            timeout(slow_operation, 100, options)

    def test_should_not_suppress_operation_errors(self):
        """Should propagate operation errors instead of suppressing them."""
        def failing_operation():
            raise ValueError("Operation failed")
        
        # Should raise ValueError, not TimeoutError
        with pytest.raises(ValueError, match="Operation failed"):
            timeout(failing_operation, 1000)

    def test_should_work_with_sync_operations(self):
        """Should work with synchronous operations."""
        def sync_operation():
            return "sync result"
        
        result = timeout(sync_operation, 1000)
        assert result == "sync result"

    def test_should_work_with_async_operations_in_sync_context(self):
        """Should work with async operations called from sync context."""
        async def async_operation():
            await asyncio.sleep(0.1)
            return "async result"
        
        # This uses the sync timeout function which should handle async operations
        result = timeout(async_operation, 500)
        assert result == "async result"


class TestTimeoutAsync:
    """Tests for timeout_async function."""

    @pytest.mark.asyncio
    async def test_should_return_result_when_async_operation_completes(self):
        """Should return result when async operation completes in time."""
        async def fast_async_operation():
            await asyncio.sleep(0.1)  # 100ms
            return "async completed"
        
        result = await timeout_async(fast_async_operation, 500)
        assert result == "async completed"

    @pytest.mark.asyncio
    async def test_should_timeout_async_operation(self):
        """Should timeout async operations that take too long."""
        async def slow_async_operation():
            await asyncio.sleep(1.0)  # 1000ms
            return "should not reach here"
        
        with pytest.raises(TimeoutError, match="Operation timed out after 200ms"):
            await timeout_async(slow_async_operation, 200)

    @pytest.mark.asyncio
    async def test_should_work_with_sync_operations_in_async_context(self):
        """Should work with sync operations in async context."""
        def sync_operation():
            time.sleep(0.1)
            return "sync in async"
        
        result = await timeout_async(sync_operation, 500)
        assert result == "sync in async"

    @pytest.mark.asyncio
    async def test_should_call_async_cleanup_on_timeout(self):
        """Should call cleanup callback on async timeout."""
        cleanup_called = [False]
        
        def cleanup():
            cleanup_called[0] = True
        
        async def slow_operation():
            await asyncio.sleep(1.0)
            return "result"
        
        options = TimeoutOptions(on_timeout=cleanup)
        
        with pytest.raises(TimeoutError):
            await timeout_async(slow_operation, 100, options)
        
        assert cleanup_called[0] is True

    @pytest.mark.asyncio
    async def test_should_handle_immediate_timeout_in_async(self):
        """Should handle immediate timeout in async context."""
        async def any_async_operation():
            return "result"
        
        with pytest.raises(TimeoutError, match="Immediate timeout"):
            await timeout_async(any_async_operation, 0)

    @pytest.mark.asyncio
    async def test_should_propagate_async_operation_errors(self):
        """Should propagate errors from async operations."""
        async def failing_async_operation():
            await asyncio.sleep(0.1)
            raise ValueError("Async operation failed")
        
        with pytest.raises(ValueError, match="Async operation failed"):
            await timeout_async(failing_async_operation, 1000)


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    def test_with_timeout_decorator(self):
        """Should work as a decorator to add timeout to functions."""
        @with_timeout(500, "Function took too long")
        def decorated_function(x):
            time.sleep(0.1)
            return f"processed {x}"
        
        result = decorated_function("test")
        assert result == "processed test"
        
        # Test timeout
        @with_timeout(100, "Too slow")
        def slow_decorated_function():
            time.sleep(1.0)
            return "result"
        
        with pytest.raises(TimeoutError, match="Too slow"):
            slow_decorated_function()

    def test_timeout_with_cleanup(self):
        """Should execute cleanup on timeout."""
        cleanup_executed = [False]
        
        def cleanup_function():
            cleanup_executed[0] = True
        
        def slow_operation():
            time.sleep(1.0)
            return "result"
        
        with pytest.raises(TimeoutError, match="Custom message"):
            timeout_with_cleanup(
                slow_operation, 
                100, 
                cleanup_function, 
                "Custom message"
            )
        
        assert cleanup_executed[0] is True

    def test_race_with_timeout(self):
        """Should return result of fastest operation."""
        def fast_operation():
            time.sleep(0.1)
            return "fast"
        
        def slow_operation():
            time.sleep(1.0)
            return "slow"
        
        result = race_with_timeout(fast_operation, slow_operation, ms=500)
        assert result == "fast"

    def test_race_with_timeout_all_timeout(self):
        """Should timeout if all operations are too slow."""
        def slow_operation_1():
            time.sleep(1.0)
            return "slow1"
        
        def slow_operation_2():
            time.sleep(1.5)
            return "slow2"
        
        with pytest.raises(TimeoutError, match="All operations timed out"):
            race_with_timeout(slow_operation_1, slow_operation_2, ms=200)

    def test_race_with_timeout_mixed_async_sync(self):
        """Should work with mixed async and sync operations."""
        def sync_operation():
            time.sleep(0.2)
            return "sync"
        
        async def async_operation():
            await asyncio.sleep(0.1)
            return "async"
        
        result = race_with_timeout(sync_operation, async_operation, ms=500)
        assert result == "async"  # Async should be faster


class TestRealWorldScenarios:
    """Tests for real-world timeout scenarios."""

    def test_network_request_timeout_simulation(self):
        """Should handle network request timeout scenarios."""
        def simulate_network_request(delay_ms):
            """Simulate network request with variable delay."""
            time.sleep(delay_ms / 1000.0)
            return {"status": "success", "data": "response"}
        
        # Fast request should succeed
        result = timeout(lambda: simulate_network_request(100), 500)
        assert result["status"] == "success"
        
        # Slow request should timeout
        with pytest.raises(TimeoutError):
            timeout(lambda: simulate_network_request(1000), 200)

    def test_database_query_timeout_with_cleanup(self):
        """Should handle database query timeout with cleanup."""
        connection_closed = [False]
        
        def close_connection():
            connection_closed[0] = True
        
        def simulate_db_query():
            time.sleep(1.0)  # Simulate slow query
            return "query result"
        
        with pytest.raises(TimeoutError):
            timeout_with_cleanup(
                simulate_db_query,
                300,  # 300ms timeout
                close_connection,
                "Database query timeout"
            )
        
        assert connection_closed[0] is True

    def test_file_processing_with_timeout(self):
        """Should handle file processing with timeout."""
        @with_timeout(1000, "File processing took too long")
        def process_file(filename):
            # Simulate file processing
            time.sleep(0.1)
            return f"processed {filename}"
        
        result = process_file("test.txt")
        assert result == "processed test.txt"

    @pytest.mark.asyncio
    async def test_concurrent_operations_with_timeout(self):
        """Should handle multiple concurrent operations with individual timeouts."""
        async def operation_with_delay(delay_ms, name):
            await asyncio.sleep(delay_ms / 1000.0)
            return f"{name} completed"
        
        # Run multiple operations with timeouts concurrently
        async def fast_op():
            return await operation_with_delay(100, "fast")
        
        async def medium_op():
            return await operation_with_delay(150, "medium")
        
        result1 = await timeout_async(fast_op, 200)
        result2 = await timeout_async(medium_op, 300)
        results = [result1, result2]
        assert "fast completed" in results
        assert "medium completed" in results

    def test_retry_with_timeout_composition(self):
        """Should compose well with retry operations."""
        import importlib.util
        import os
        _retry_spec = importlib.util.spec_from_file_location(
            "retry_module",
            os.path.join(os.path.dirname(__file__), '..', 'retry', '__init__.py'),
        )
        _retry_mod = importlib.util.module_from_spec(_retry_spec)
        _retry_spec.loader.exec_module(_retry_mod)
        retry_with_fixed_delay = _retry_mod.retry_with_fixed_delay
        
        attempts = [0]
        
        def flaky_operation_with_delay():
            attempts[0] += 1
            time.sleep(0.1)  # Each attempt takes 100ms
            if attempts[0] < 3:
                raise ValueError("Temporary failure")
            return "success after retries"
        
        # Each retry attempt has 200ms timeout, should work fine
        def timed_operation():
            return timeout(flaky_operation_with_delay, 200)
        
        result = retry_with_fixed_delay(timed_operation, max_attempts=5, delay_ms=10)
        assert result == "success after retries"
        assert attempts[0] == 3


class TestProvedRules:
    """Spec S11 to S13: the rules proved in Lean (23 Nov 2026)."""

    def test_s11_the_limit_is_a_limit_sync(self):
        start = time.time()
        with pytest.raises(TimeoutError):
            timeout(lambda: time.sleep(1.0), 100)
        assert time.time() - start < 0.5

    def test_s11_the_limit_is_a_limit_async(self):
        async def slow():
            await asyncio.sleep(1.0)

        start = time.time()
        with pytest.raises(TimeoutError):
            asyncio.run(timeout_async(slow, 100))
        assert time.time() - start < 0.5

    def test_s12_own_timeout_error_is_not_renamed_sync(self):
        import builtins
        own = builtins.TimeoutError("socket timed out")
        cleaned = []

        def work():
            raise own

        with pytest.raises(builtins.TimeoutError) as caught:
            timeout(work, 500, TimeoutOptions(on_timeout=lambda: cleaned.append(1)))
        assert caught.value is own and not isinstance(caught.value, TimeoutError) and not cleaned

    def test_s12_own_timeout_error_is_not_renamed_async(self):
        import builtins
        own = builtins.TimeoutError("socket timed out")
        cleaned = []

        async def work():
            raise own

        with pytest.raises(builtins.TimeoutError) as caught:
            asyncio.run(timeout_async(work, 500, TimeoutOptions(on_timeout=lambda: cleaned.append(1))))
        assert caught.value is own and not cleaned

    def test_s13_failing_cleanup_still_ends_the_call(self):
        def cleanup():
            raise RuntimeError("cleanup failed")

        start = time.time()
        with pytest.raises(RuntimeError, match="cleanup failed"):
            timeout(lambda: time.sleep(1.0), 50, TimeoutOptions(on_timeout=cleanup))
        assert time.time() - start < 0.5

    @pytest.mark.parametrize("ms", [float("inf"), 1e300, 2 ** 63])
    def test_a_limit_beyond_what_a_wait_can_hold_is_no_limit(self, ms):
        def work():
            time.sleep(0.03)
            return "ok"

        assert timeout(work, ms) == "ok"
        assert asyncio.run(timeout_async(work, ms)) == "ok"

    def test_a_limit_that_is_not_a_number_fails_at_once_like_zero(self):
        started = []
        with pytest.raises(TimeoutError, match="Immediate"):
            timeout(lambda: started.append(1), float("nan"))
        with pytest.raises(TimeoutError, match="Immediate"):
            asyncio.run(timeout_async(lambda: started.append(1), float("nan")))
        assert not started


class TestAsyncWorkHandedBack:
    """The limit is on the work, however the operation hands it over (SPEC: "The limit is a limit")."""

    @staticmethod
    async def _slow():
        await asyncio.sleep(0.5)
        return "late"

    @staticmethod
    async def _quick():
        await asyncio.sleep(0.01)
        return "ok"

    def test_a_plain_function_that_hands_back_async_work_is_under_the_limit(self):
        with pytest.raises(TimeoutError):
            asyncio.run(timeout_async(lambda: self._slow(), 50))
        with pytest.raises(TimeoutError):
            timeout(lambda: self._slow(), 50)
        with pytest.raises(TimeoutError):
            race_with_timeout(lambda: self._slow(), ms=50)

    def test_and_its_result_comes_out_not_the_work_itself(self):
        assert asyncio.run(timeout_async(lambda: self._quick(), 1000)) == "ok"
        assert timeout(lambda: self._quick(), 1000) == "ok"
        assert race_with_timeout(lambda: self._slow(), lambda: self._quick(), ms=1000) == "ok"

    def test_its_own_error_comes_out(self):
        async def fails():
            raise KeyError("mine")

        with pytest.raises(KeyError):
            asyncio.run(timeout_async(lambda: fails(), 1000))
        with pytest.raises(KeyError):
            timeout(lambda: fails(), 1000)

    def test_with_timeout_limits_an_async_function(self):
        ended = []

        @with_timeout(50, "Too slow")
        async def fetch(x):
            await asyncio.sleep(0.3)
            ended.append(x)
            return x

        @with_timeout(1000)
        async def quick(x):
            return x

        async def main():
            with pytest.raises(TimeoutError, match="Too slow"):
                await fetch(1)
            return await quick(2)

        assert asyncio.run(main()) == 2
        assert ended == []

    def test_with_timeout_limits_async_work_behind_another_decorator(self):
        def logged(func):
            def wrapper(*args):
                return func(*args)
            return wrapper

        @with_timeout(50, "Too slow")
        @logged
        async def slow():
            await asyncio.sleep(0.5)

        @with_timeout(1000)
        @logged
        async def quick(lock):  # the caller's loop, so its locks and connections work
            async with lock:
                return "ok"

        async def main():
            with pytest.raises(TimeoutError, match="Too slow"):
                await slow()
            lock = asyncio.Lock()
            await lock.acquire()
            asyncio.get_running_loop().call_later(0.02, lock.release)
            return await quick(lock)

        assert asyncio.run(main()) == "ok"
        assert with_timeout(1000)(lambda: self._quick())() == "ok"  # no loop: run to its end

    def test_an_exit_in_a_plain_function_can_still_be_caught(self):
        def leave():
            raise SystemExit(3)

        async def main():
            with pytest.raises(SystemExit):
                await timeout_async(leave, 1000)
            return "still here"

        assert asyncio.run(main()) == "still here"


class TestStuckWork:
    """Work that does not end must not cost the calls after it."""

    def test_quick_work_after_many_stuck_calls_still_runs(self):
        import threading
        free = threading.Event()
        end = threading.Timer(3.0, free.set)  # so that a failing run of this test ends too
        end.start()

        async def main():
            for _ in range(40):  # more than the event loop's own pool ever holds
                with pytest.raises(TimeoutError):
                    await timeout_async(free.wait, 5)
            return await timeout_async(lambda: "quick", 1000)

        try:
            assert asyncio.run(asyncio.wait_for(main(), 5)) == "quick"
        finally:
            free.set()
            end.cancel()

    def test_the_program_does_not_wait_for_stuck_work(self):
        start = time.time()
        with pytest.raises(TimeoutError):
            asyncio.run(timeout_async(lambda: time.sleep(1.0), 50))
        assert time.time() - start < 0.5


class TestEveryFormKeepsTheRules:
    """The rules hold for every form of the brick, not only for `timeout` on a plain function (25 Dec 2026)."""

    @staticmethod
    def _late(value="late"):
        async def work():
            await asyncio.sleep(0.6)
            return value
        return work

    @pytest.mark.parametrize("ms", [2 ** 31, 10 ** 13, sys.maxsize, float("inf")])
    def test_a_very_wide_limit_takes_no_answer_away(self, ms):
        def work():
            time.sleep(0.05)
            return 7

        assert timeout(work, ms) == 7
        assert asyncio.run(timeout_async(work, ms)) == 7

    def test_a_plain_function_that_gives_back_a_coroutine_is_waited_for(self):
        async def fetch(url):
            await asyncio.sleep(0.01)
            return "page " + url

        assert timeout(lambda: fetch("a"), 2000) == "page a"
        assert asyncio.run(timeout_async(lambda: fetch("b"), 2000)) == "page b"

    def test_and_the_limit_holds_for_it(self):
        with pytest.raises(TimeoutError):
            timeout(lambda: self._late()(), 50)
        with pytest.raises(TimeoutError):
            asyncio.run(timeout_async(lambda: self._late()(), 50))

    def test_with_timeout_limits_a_coroutine_function(self):
        async def call(ms):
            return await with_timeout(ms, "too slow")(self._late("done"))()

        assert asyncio.run(call(5000)) == "done"
        with pytest.raises(TimeoutError, match="too slow"):
            asyncio.run(call(50))

    def test_abandoned_work_does_not_keep_new_work_from_starting(self):
        import threading
        release = threading.Event()

        async def main():
            for _ in range(40):  # more than the event loop's own pool has threads
                with pytest.raises(TimeoutError):
                    await timeout_async(lambda: release.wait(20), 5)
            return await timeout_async(lambda: "quick", 2000)

        try:
            assert asyncio.run(main()) == "quick"
        finally:
            release.set()

    def test_race_the_limit_is_a_limit(self):
        start = time.time()
        with pytest.raises(TimeoutError):
            race_with_timeout(lambda: time.sleep(1.0), ms=100)
        assert time.time() - start < 0.5

    def test_race_the_winner_does_not_wait_for_the_losers(self):
        def fast():
            time.sleep(0.05)
            return "fast"

        start = time.time()
        assert race_with_timeout(fast, lambda: time.sleep(1.0), ms=5000) == "fast"
        assert time.time() - start < 0.5

    def test_race_the_works_own_timeout_error_is_not_renamed(self):
        import builtins
        own = builtins.TimeoutError("socket timed out")

        def work():
            raise own

        with pytest.raises(builtins.TimeoutError) as caught:
            race_with_timeout(work, ms=2000)
        assert caught.value is own

    @pytest.mark.parametrize("ms", [0, -5])
    def test_race_zero_or_less_does_not_start_the_work(self, ms):
        started = []

        async def work():
            started.append(1)
            return 7

        with pytest.raises(TimeoutError):
            race_with_timeout(work, lambda: started.append(2), ms=ms)
        time.sleep(0.05)
        assert not started

    def test_race_the_first_to_end_wins_though_another_ends_right_after(self):
        async def first():
            return "first"

        async def next_turn():
            await asyncio.sleep(0)  # ends one turn of the event loop later
            raise ValueError("second")

        for _ in range(20):
            assert race_with_timeout(first, next_turn, ms=2000) == "first"
            assert race_with_timeout(next_turn, first, ms=2000) == "first"

    def test_race_a_failure_that_comes_second_is_not_reported(self, caplog):
        import gc

        async def fine():
            return 7

        async def fails():
            raise ValueError("second")

        assert race_with_timeout(fine, fails, ms=2000) == 7
        gc.collect()
        assert not caplog.records  # "Task exception was never retrieved", with a traceback
