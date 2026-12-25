"""
Tests for retry primitive.
"""

import pytest
import asyncio
import time
import sys
import threading
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    retry, retry_async, RetryOptions, BackoffStrategy,
    retry_with_exponential_backoff, retry_with_fixed_delay,
    retry_on_specific_errors, retry_with_logging
)


class TestRetry:
    """Tests for retry function."""

    def test_should_return_result_on_first_success(self):
        """Should return result immediately if operation succeeds on first try."""
        def always_succeeds():
            return "success"
        
        result = retry(always_succeeds)
        assert result == "success"

    def test_should_retry_on_failure_and_eventually_succeed(self):
        """Should retry failed operations and return result when it succeeds."""
        attempts = [0]  # Use list to allow modification
        
        def flaky_operation():
            attempts[0] += 1
            if attempts[0] < 3:
                raise ValueError("Temporary failure")
            return "success"
        
        options = RetryOptions(max_attempts=5, delay_ms=10)
        result = retry(flaky_operation, options)
        
        assert result == "success"
        assert attempts[0] == 3  # Should have taken 3 attempts

    def test_should_raise_last_exception_when_all_attempts_fail(self):
        """Should raise the last exception when all retry attempts are exhausted."""
        def always_fails():
            raise ValueError("Always fails")
        
        options = RetryOptions(max_attempts=3, delay_ms=10)
        
        with pytest.raises(ValueError, match="Always fails"):
            retry(always_fails, options)

    def test_should_use_default_options_when_none_provided(self):
        """Should use default retry options when none provided."""
        attempts = [0]
        
        def flaky_operation():
            attempts[0] += 1
            if attempts[0] < 2:
                raise ValueError("Fail first time")
            return "success"
        
        # Should use default: 3 attempts, 1000ms delay, exponential backoff
        result = retry(flaky_operation)
        assert result == "success"

    def test_should_respect_max_attempts(self):
        """Should stop retrying after max_attempts is reached."""
        attempts = [0]
        
        def always_fails():
            attempts[0] += 1
            raise ValueError(f"Attempt {attempts[0]} failed")
        
        options = RetryOptions(max_attempts=3, delay_ms=1)
        
        with pytest.raises(ValueError, match="Attempt 3 failed"):
            retry(always_fails, options)
        
        assert attempts[0] == 3  # Exactly 3 attempts

    def test_should_call_on_retry_callback(self):
        """Should call on_retry callback before each retry."""
        retry_calls = []
        
        def on_retry_callback(error, attempt):
            retry_calls.append((str(error), attempt))
        
        attempts = [0]
        def flaky_operation():
            attempts[0] += 1
            if attempts[0] < 3:
                raise ValueError(f"Fail {attempts[0]}")
            return "success"
        
        options = RetryOptions(
            max_attempts=5,
            delay_ms=1,
            on_retry=on_retry_callback
        )
        
        result = retry(flaky_operation, options)
        
        assert result == "success"
        assert len(retry_calls) == 2  # Called before attempt 2 and 3
        assert retry_calls[0] == ("Fail 1", 1)
        assert retry_calls[1] == ("Fail 2", 2)

    def test_should_respect_should_retry_predicate(self):
        """Should only retry when should_retry returns True."""
        def should_only_retry_value_errors(error, attempt):
            return isinstance(error, ValueError)
        
        def fails_with_runtime_error():
            raise RuntimeError("Should not retry this")
        
        options = RetryOptions(
            max_attempts=3,
            delay_ms=1,
            should_retry=should_only_retry_value_errors
        )
        
        # Should not retry RuntimeError, fail immediately
        with pytest.raises(RuntimeError, match="Should not retry this"):
            retry(fails_with_runtime_error, options)

    def test_backoff_strategies(self):
        """Should use correct delays for different backoff strategies."""
        import unittest.mock
        
        with unittest.mock.patch('time.sleep') as mock_sleep:
            attempts = [0]
            
            def fail_twice():
                attempts[0] += 1
                if attempts[0] < 3:
                    raise ValueError("Fail")
                return "success"
            
            # Test fixed backoff
            attempts[0] = 0
            options = RetryOptions(max_attempts=3, delay_ms=100, backoff=BackoffStrategy.FIXED)
            retry(fail_twice, options)
            
            expected_fixed_calls = [unittest.mock.call(0.1), unittest.mock.call(0.1)]
            mock_sleep.assert_has_calls(expected_fixed_calls)
            
            # Test exponential backoff
            mock_sleep.reset_mock()
            attempts[0] = 0
            options = RetryOptions(max_attempts=3, delay_ms=100, backoff=BackoffStrategy.EXPONENTIAL)
            retry(fail_twice, options)
            
            expected_exponential_calls = [unittest.mock.call(0.1), unittest.mock.call(0.2)]
            mock_sleep.assert_has_calls(expected_exponential_calls)
            
            # Test linear backoff
            mock_sleep.reset_mock()
            attempts[0] = 0
            options = RetryOptions(max_attempts=3, delay_ms=100, backoff=BackoffStrategy.LINEAR)
            retry(fail_twice, options)
            
            expected_linear_calls = [unittest.mock.call(0.1), unittest.mock.call(0.2)]
            mock_sleep.assert_has_calls(expected_linear_calls)


class TestRetryAsync:
    """Tests for retry_async function."""

    @pytest.mark.asyncio
    async def test_should_work_with_async_operations(self):
        """Should work with async operations."""
        attempts = [0]
        
        async def flaky_async_operation():
            attempts[0] += 1
            if attempts[0] < 3:
                raise ValueError("Async failure")
            return "async success"
        
        options = RetryOptions(max_attempts=5, delay_ms=10)
        result = await retry_async(flaky_async_operation, options)
        
        assert result == "async success"
        assert attempts[0] == 3

    @pytest.mark.asyncio
    async def test_should_work_with_sync_operations_in_async_context(self):
        """Should work with sync operations in async context."""
        attempts = [0]
        
        def sync_operation():
            attempts[0] += 1
            if attempts[0] < 2:
                raise ValueError("Sync failure in async context")
            return "sync result"
        
        options = RetryOptions(max_attempts=3, delay_ms=10)
        result = await retry_async(sync_operation, options)
        
        assert result == "sync result"
        assert attempts[0] == 2

    @pytest.mark.asyncio
    async def test_should_use_async_sleep(self):
        """Should use asyncio.sleep for delays."""
        import unittest.mock
        
        with unittest.mock.patch('asyncio.sleep') as mock_sleep:
            attempts = [0]
            
            async def fail_once():
                attempts[0] += 1
                if attempts[0] < 2:
                    raise ValueError("Fail")
                return "success"
            
            options = RetryOptions(max_attempts=3, delay_ms=100)
            result = await retry_async(fail_once, options)
            
            assert result == "success"
            mock_sleep.assert_called_once_with(0.1)

    @pytest.mark.asyncio
    async def test_should_handle_async_exceptions(self):
        """Should properly handle exceptions from async operations."""
        async def always_fails_async():
            raise ValueError("Async failure")
        
        options = RetryOptions(max_attempts=2, delay_ms=10)
        
        with pytest.raises(ValueError, match="Async failure"):
            await retry_async(always_fails_async, options)


class TestConvenienceFunctions:
    """Tests for convenience retry functions."""

    def test_retry_with_exponential_backoff(self):
        """Should use exponential backoff strategy."""
        attempts = [0]
        
        def fail_once():
            attempts[0] += 1
            if attempts[0] < 2:
                raise ValueError("Fail")
            return "success"
        
        result = retry_with_exponential_backoff(fail_once, max_attempts=3, initial_delay_ms=10)
        assert result == "success"

    def test_retry_with_fixed_delay(self):
        """Should use fixed delay strategy."""
        attempts = [0]
        
        def fail_once():
            attempts[0] += 1
            if attempts[0] < 2:
                raise ValueError("Fail")
            return "success"
        
        result = retry_with_fixed_delay(fail_once, max_attempts=3, delay_ms=10)
        assert result == "success"

    def test_retry_on_specific_errors(self):
        """Should only retry on specific error types."""
        def fails_with_value_error():
            raise ValueError("Should retry this")
        
        def fails_with_runtime_error():
            raise RuntimeError("Should not retry this")
        
        # Should retry ValueError
        with pytest.raises(ValueError):
            retry_on_specific_errors(
                fails_with_value_error,
                (ValueError,),
                max_attempts=2,
                delay_ms=1
            )
        
        # Should not retry RuntimeError (fail immediately)
        with pytest.raises(RuntimeError):
            retry_on_specific_errors(
                fails_with_runtime_error,
                (ValueError,),
                max_attempts=3,
                delay_ms=1
            )

    def test_retry_with_logging(self):
        """Should log retry attempts."""
        log_messages = []
        
        def custom_logger(message):
            log_messages.append(message)
        
        attempts = [0]
        
        def fail_twice():
            attempts[0] += 1
            if attempts[0] < 3:
                raise ValueError(f"Attempt {attempts[0]} failed")
            return "success"
        
        result = retry_with_logging(
            fail_twice,
            max_attempts=5,
            delay_ms=1,
            logger=custom_logger
        )
        
        assert result == "success"
        assert len(log_messages) == 2
        assert "Retry attempt 1 failed with ValueError: Attempt 1 failed" in log_messages[0]
        assert "Retry attempt 2 failed with ValueError: Attempt 2 failed" in log_messages[1]


class TestRealWorldScenarios:
    """Tests for real-world retry scenarios."""

    def test_network_request_simulation(self):
        """Should handle simulated network request failures."""
        attempts = [0]
        
        def simulated_network_request():
            attempts[0] += 1
            if attempts[0] < 3:
                # Simulate different types of network errors
                if attempts[0] == 1:
                    raise ConnectionError("Network timeout")
                else:
                    raise TimeoutError("Request timeout")
            return {"status": "success", "data": "response"}
        
        def should_retry_network_errors(error, attempt):
            return isinstance(error, (ConnectionError, TimeoutError))
        
        options = RetryOptions(
            max_attempts=5,
            delay_ms=10,
            backoff=BackoffStrategy.EXPONENTIAL,
            should_retry=should_retry_network_errors
        )
        
        result = retry(simulated_network_request, options)
        assert result == {"status": "success", "data": "response"}
        assert attempts[0] == 3

    def test_database_operation_simulation(self):
        """Should handle simulated database operation failures."""
        attempts = [0]
        
        def simulated_db_operation():
            attempts[0] += 1
            if attempts[0] < 2:
                raise ConnectionError("Database connection lost")
            return "Data retrieved successfully"
        
        result = retry_on_specific_errors(
            simulated_db_operation,
            (ConnectionError,),
            max_attempts=3,
            delay_ms=5
        )
        
        assert result == "Data retrieved successfully"
        assert attempts[0] == 2

    def test_file_operation_with_permission_error(self):
        """Should not retry on permission errors (permanent failures)."""
        def file_operation_with_permission_error():
            raise PermissionError("Access denied")
        
        def should_not_retry_permission_errors(error, attempt):
            return not isinstance(error, PermissionError)
        
        options = RetryOptions(
            max_attempts=3,
            delay_ms=1,
            should_retry=should_not_retry_permission_errors
        )
        
        # Should fail immediately on PermissionError
        with pytest.raises(PermissionError):
            retry(file_operation_with_permission_error, options)


class TestProvedRules:
    """Spec S4 (corrected) and S13 to S16: the rules proved in Lean (23 Nov 2026)."""

    def test_s4_exponential_waits_and_none_after_the_last(self):
        at = []

        def fails():
            at.append(time.time())
            raise ValueError("x")

        with pytest.raises(ValueError):
            retry(fails, RetryOptions(max_attempts=4, delay_ms=40))
        ended = time.time()
        waits = [(b - a) * 1000 for a, b in zip(at, at[1:])]
        assert len(at) == 4
        for got, want in zip(waits, (40, 80, 160)):
            assert want - 5 <= got < want + 35
        assert (ended - at[-1]) * 1000 < 30

    @pytest.mark.parametrize("max_attempts", [0, -3])
    def test_s13_at_least_one_attempt(self, max_attempts):
        calls = []
        assert retry(lambda: calls.append(1) or "ran", RetryOptions(max_attempts=max_attempts)) == "ran"
        assert len(calls) == 1
        boom = ValueError("boom")

        def fails():
            raise boom

        with pytest.raises(ValueError) as caught:
            retry(fails, RetryOptions(max_attempts=max_attempts, delay_ms=0))
        assert caught.value is boom

    def test_s14_callbacks_are_one_fewer_than_attempts(self):
        calls, seen = [], []

        def fails():
            calls.append(1)
            raise ValueError("x")

        with pytest.raises(ValueError):
            retry(fails, RetryOptions(max_attempts=4, delay_ms=0, on_retry=lambda _e, n: seen.append(n)))
        assert len(calls) == 4 and seen == [1, 2, 3]

    def test_s15_a_plain_function_returning_a_coroutine_is_awaited(self):
        attempts = []

        async def flaky():
            attempts.append(1)
            if len(attempts) < 3:
                raise ValueError("not yet")
            return "ok"

        result = asyncio.run(retry_async(lambda: flaky(), RetryOptions(max_attempts=5, delay_ms=1)))
        assert result == "ok" and len(attempts) == 3

    def test_s16_a_negative_delay_never_hides_the_error(self):
        calls = []

        def fails():
            calls.append(1)
            raise ValueError("boom")

        with pytest.raises(ValueError, match="boom"):
            retry(fails, RetryOptions(max_attempts=2, delay_ms=-5))
        assert len(calls) == 2

    @pytest.mark.parametrize("name, waits", [("fixed", [100, 100, 100]), ("linear", [100, 200, 300]), ("exponential", [100, 200, 400])])
    def test_s4_s5_s6_a_strategy_given_by_the_specs_word_for_it(self, name, waits):
        """backoff="fixed" and "linear" used to wait 100, 200, 400 without a word (25 Dec 2026)."""
        import unittest.mock

        def fails():
            raise ValueError("x")

        for backoff in (name, BackoffStrategy(name)):
            with unittest.mock.patch("time.sleep") as slept, pytest.raises(ValueError):
                retry(fails, RetryOptions(max_attempts=4, delay_ms=100, backoff=backoff))
            assert [c.args[0] * 1000 for c in slept.call_args_list] == waits
            with unittest.mock.patch("asyncio.sleep") as slept, pytest.raises(ValueError):
                asyncio.run(retry_async(fails, RetryOptions(max_attempts=4, delay_ms=100, backoff=backoff)))
            assert [c.args[0] * 1000 for c in slept.call_args_list] == waits

    @pytest.mark.parametrize("max_attempts", [float("nan"), float("inf"), None])
    def test_s13_a_limit_that_is_not_a_number_is_the_default(self, max_attempts):
        """int() refused it before the first attempt, so the work never ran (25 Dec 2026). TypeScript: 3."""
        def fails():
            calls.append(1)
            raise ValueError("boom")

        for run in (retry, lambda work, options: asyncio.run(retry_async(work, options))):
            calls = []
            assert run(lambda: "ran", RetryOptions(max_attempts=max_attempts)) == "ran"
            with pytest.raises(ValueError, match="boom"):
                run(fails, RetryOptions(max_attempts=max_attempts, delay_ms=0))
            assert len(calls) == 3


class TestWaitsBeyondAClock:
    """No delay may replace the operation's error with one of its own (SPEC, on negative delays)."""

    @pytest.mark.parametrize("backoff", list(BackoffStrategy))
    @pytest.mark.parametrize("base", [float("inf"), 1e300, 2 ** 80, 0.5, 0.0, float("nan"), -5])
    def test_the_wait_is_always_one_that_sleep_takes(self, base, backoff, monkeypatch):
        longest = retry.__globals__["_LONGEST_WAIT_S"]  # not by module name: every brick is "__init__" here
        waits = []

        def sleep(seconds):
            assert 0 <= seconds <= longest
            waits.append(seconds)

        monkeypatch.setattr(time, "sleep", sleep)

        def boom():
            raise KeyError("mine")

        with pytest.raises(KeyError):
            retry(boom, RetryOptions(max_attempts=1100, delay_ms=base, backoff=backoff))
        assert len(waits) == 1099
        assert waits == sorted(waits)

    @pytest.mark.parametrize("base", [float("inf"), 1e300, 2 ** 80])
    def test_an_endless_delay_waits_on_the_real_clock(self, base):
        calls, ended = [], []

        def boom():
            calls.append(1)
            raise KeyError("mine")

        def run():
            try:
                retry(boom, RetryOptions(max_attempts=2, delay_ms=base))
            except BaseException as err:  # noqa: BLE001 - whatever ended the wait is the fault
                ended.append(err)

        thread = threading.Thread(target=run, daemon=True)
        thread.start()
        thread.join(0.2)
        assert thread.is_alive() and calls == [1] and not ended
