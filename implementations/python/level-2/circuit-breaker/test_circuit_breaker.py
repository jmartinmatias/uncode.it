"""
Test suite for circuit-breaker primitive - Fault Tolerance
"""

import pytest
import time
import asyncio
import sys
import os
from unittest.mock import Mock
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    CircuitBreaker, CircuitBreakerState, CircuitBreakerOptions,
    CircuitBreakerOpenError,
    circuit_breaker, get_circuit_breaker, clear_circuit_breakers,
    BulkheadCircuitBreaker
)

class TestBasicCircuitBreakerFunctionality:
    """Test basic circuit breaker operations."""
    
    def test_should_create_circuit_breaker_with_default_options(self):
        cb = CircuitBreaker()
        assert cb.get_state() == CircuitBreakerState.CLOSED
        assert cb.get_failure_count() == 0
    
    def test_should_create_circuit_breaker_with_custom_options(self):
        options = CircuitBreakerOptions(failure_threshold=3, timeout=30.0)
        cb = CircuitBreaker(options)
        assert cb.options.failure_threshold == 3
        assert cb.options.timeout == 30.0
    
    def test_should_allow_calls_when_closed(self):
        cb = CircuitBreaker()
        
        def test_func(x):
            return x * 2
        
        wrapped = cb(test_func)
        result = wrapped(5)
        assert result == 10
    
    def test_should_track_successful_calls(self):
        success_callback = Mock()
        options = CircuitBreakerOptions(on_success=success_callback)
        cb = CircuitBreaker(options)
        
        def test_func():
            return "success"
        
        wrapped = cb(test_func)
        result = wrapped()
        
        assert result == "success"
        success_callback.assert_called_once_with("success")

class TestCircuitBreakerStates:
    """Test circuit breaker state transitions."""
    
    def test_should_open_after_failure_threshold(self):
        options = CircuitBreakerOptions(failure_threshold=3, failure_timeout=1.0)
        cb = CircuitBreaker(options)
        
        def failing_func():
            raise ValueError("Test error")
        
        wrapped = cb(failing_func)
        
        # Should remain closed for first few failures
        for i in range(2):
            with pytest.raises(ValueError):
                wrapped()
            assert cb.get_state() == CircuitBreakerState.CLOSED
        
        # Should open after threshold reached
        with pytest.raises(ValueError):
            wrapped()
        assert cb.get_state() == CircuitBreakerState.OPEN
    
    def test_should_reject_calls_when_open(self):
        cb = CircuitBreaker()
        cb.force_open()  # Manually force open
        
        def test_func():
            return "should not execute"
        
        wrapped = cb(test_func)
        
        with pytest.raises(CircuitBreakerOpenError):
            wrapped()
    
    def test_should_transition_to_half_open_after_timeout(self):
        options = CircuitBreakerOptions(timeout=0.1)  # Short timeout for testing
        cb = CircuitBreaker(options)
        cb.force_open()
        
        assert cb.get_state() == CircuitBreakerState.OPEN
        
        # Wait for timeout
        time.sleep(0.15)
        
        # Check state should trigger transition
        assert cb.get_state() == CircuitBreakerState.HALF_OPEN
    
    def test_should_close_after_successful_half_open_call(self):
        options = CircuitBreakerOptions(timeout=0.1, success_threshold=1)
        cb = CircuitBreaker(options)
        cb.force_open()
        
        def working_func():
            return "success"
        
        wrapped = cb(working_func)
        
        # Wait for timeout to reach half-open
        time.sleep(0.15)
        
        # Successful call should close circuit
        result = wrapped()
        assert result == "success"
        assert cb.get_state() == CircuitBreakerState.CLOSED
    
    def test_should_reopen_on_failure_in_half_open(self):
        options = CircuitBreakerOptions(timeout=0.1)
        cb = CircuitBreaker(options)
        cb.force_open()
        
        def failing_func():
            raise RuntimeError("Still failing")
        
        wrapped = cb(failing_func)
        
        # Wait for timeout to reach half-open
        time.sleep(0.15)
        
        # Failure should reopen circuit
        with pytest.raises(RuntimeError):
            wrapped()
        assert cb.get_state() == CircuitBreakerState.OPEN

class TestDecoratorSyntax:
    """Test circuit breaker decorator syntax."""
    
    def test_should_work_as_simple_decorator(self):
        @circuit_breaker
        def test_func(x):
            return x * 2
        
        result = test_func(5)
        assert result == 10
    
    def test_should_work_as_parametrized_decorator(self):
        @circuit_breaker(failure_threshold=2, timeout=30)
        def test_func():
            return "success"
        
        result = test_func()
        assert result == "success"
    
    def test_should_work_as_wrapper_function(self):
        def original_func(x):
            return x + 1
        
        wrapped = circuit_breaker(original_func, failure_threshold=3)
        result = wrapped(5)
        assert result == 6

class TestAsyncSupport:
    """Test circuit breaker with async functions."""
    
    @pytest.mark.asyncio
    async def test_should_wrap_async_functions(self):
        cb = CircuitBreaker()
        
        async def async_func(x):
            await asyncio.sleep(0.01)
            return x * 2
        
        wrapped = cb(async_func)
        result = await wrapped(5)
        assert result == 10
    
    @pytest.mark.asyncio
    async def test_should_handle_async_failures(self):
        options = CircuitBreakerOptions(failure_threshold=2)
        cb = CircuitBreaker(options)
        
        async def failing_async_func():
            await asyncio.sleep(0.01)
            raise ValueError("Async error")
        
        wrapped = cb(failing_async_func)
        
        # First failure
        with pytest.raises(ValueError):
            await wrapped()
        assert cb.get_state() == CircuitBreakerState.CLOSED
        
        # Second failure should open circuit
        with pytest.raises(ValueError):
            await wrapped()
        assert cb.get_state() == CircuitBreakerState.OPEN
    
    @pytest.mark.asyncio
    async def test_should_reject_async_calls_when_open(self):
        cb = CircuitBreaker()
        cb.force_open()
        
        async def async_func():
            return "should not execute"
        
        wrapped = cb(async_func)
        
        with pytest.raises(CircuitBreakerOpenError):
            await wrapped()

class TestFailureDetection:
    """Test failure detection and exception handling."""
    
    def test_should_detect_specific_exception_types(self):
        options = CircuitBreakerOptions(
            failure_threshold=2,
            failure_exceptions=(ValueError, RuntimeError)
        )
        cb = CircuitBreaker(options)
        
        def test_func(error_type):
            if error_type == "value":
                raise ValueError("Value error")
            elif error_type == "runtime":
                raise RuntimeError("Runtime error")
            elif error_type == "other":
                raise TypeError("Type error")
            return "success"
        
        wrapped = cb(test_func)
        
        # ValueError should count as failure
        with pytest.raises(ValueError):
            wrapped("value")
        assert cb.get_failure_count() == 1
        
        # RuntimeError should count as failure
        with pytest.raises(RuntimeError):
            wrapped("runtime")
        assert cb.get_state() == CircuitBreakerState.OPEN
        
        # Reset for next test
        cb.reset()
        
        # TypeError should NOT count as failure (not in failure_exceptions)
        with pytest.raises(TypeError):
            wrapped("other")
        assert cb.get_failure_count() == 0
        assert cb.get_state() == CircuitBreakerState.CLOSED
    
    def test_should_use_sliding_window_for_failures(self):
        options = CircuitBreakerOptions(
            failure_threshold=3, 
            failure_timeout=0.2  # 200ms window
        )
        cb = CircuitBreaker(options)
        
        def failing_func():
            raise ValueError("Error")
        
        wrapped = cb(failing_func)
        
        # Trigger 2 failures
        for _ in range(2):
            with pytest.raises(ValueError):
                wrapped()
        
        assert cb.get_failure_count() == 2
        assert cb.get_state() == CircuitBreakerState.CLOSED
        
        # Wait for sliding window to expire
        time.sleep(0.25)
        
        # Check should clean up old failures
        assert cb.get_failure_count() == 0
        
        # Should take 3 more failures to open (not 1)
        for _ in range(2):
            with pytest.raises(ValueError):
                wrapped()
        assert cb.get_state() == CircuitBreakerState.CLOSED
        
        # This should open it
        with pytest.raises(ValueError):
            wrapped()
        assert cb.get_state() == CircuitBreakerState.OPEN

class TestCallbacks:
    """Test circuit breaker callbacks."""
    
    def test_should_call_state_change_callback(self):
        state_changes = []
        
        def on_state_change(old_state, new_state):
            state_changes.append((old_state, new_state))
        
        options = CircuitBreakerOptions(
            failure_threshold=2,
            on_state_change=on_state_change
        )
        cb = CircuitBreaker(options)
        
        def failing_func():
            raise ValueError("Error")
        
        wrapped = cb(failing_func)
        
        # Trigger failures to open circuit
        for _ in range(2):
            with pytest.raises(ValueError):
                wrapped()
        
        # Should have recorded state change
        assert len(state_changes) == 1
        assert state_changes[0] == (CircuitBreakerState.CLOSED, CircuitBreakerState.OPEN)
    
    def test_should_call_failure_callback(self):
        failures = []
        
        def on_failure(exception):
            failures.append(exception)
        
        options = CircuitBreakerOptions(on_failure=on_failure)
        cb = CircuitBreaker(options)
        
        def failing_func():
            raise ValueError("Test error")
        
        wrapped = cb(failing_func)
        
        with pytest.raises(ValueError):
            wrapped()
        
        assert len(failures) == 1
        assert isinstance(failures[0], ValueError)
        assert str(failures[0]) == "Test error"

class TestCircuitBreakerManagement:
    """Test circuit breaker management functions."""
    
    def test_should_get_named_circuit_breaker(self):
        clear_circuit_breakers()  # Clean slate
        
        cb1 = get_circuit_breaker('service1')
        cb2 = get_circuit_breaker('service1')  # Same name
        cb3 = get_circuit_breaker('service2')  # Different name
        
        assert cb1 is cb2  # Should be same instance
        assert cb1 is not cb3  # Should be different instance
    
    def test_should_create_named_breaker_with_options(self):
        clear_circuit_breakers()
        
        options = CircuitBreakerOptions(failure_threshold=10)
        cb = get_circuit_breaker('custom_service', options)
        
        assert cb.options.failure_threshold == 10
    
    def test_should_reset_circuit_breaker(self):
        cb = CircuitBreaker()
        
        # Force some failures
        cb._on_failure(ValueError("test"))
        cb._on_failure(ValueError("test"))
        cb.force_open()
        
        assert cb.get_state() == CircuitBreakerState.OPEN
        assert cb.get_failure_count() > 0
        
        # Reset should clear everything
        cb.reset()
        
        assert cb.get_state() == CircuitBreakerState.CLOSED
        assert cb.get_failure_count() == 0
    
    def test_should_get_circuit_breaker_stats(self):
        cb = CircuitBreaker()
        
        stats = cb.get_stats()
        
        assert 'state' in stats
        assert 'failure_count' in stats
        assert 'success_count' in stats
        assert 'last_failure_time' in stats
        assert 'state_change_time' in stats
        assert 'time_since_state_change' in stats
        
        assert stats['state'] == 'closed'
        assert stats['failure_count'] == 0

class TestBulkheadCircuitBreaker:
    """Test bulkhead circuit breaker pattern."""
    
    def test_should_create_separate_breakers_per_resource(self):
        bulkhead = BulkheadCircuitBreaker()
        
        cb1 = bulkhead.get_breaker('database')
        cb2 = bulkhead.get_breaker('api')
        cb3 = bulkhead.get_breaker('database')  # Same resource
        
        assert cb1 is not cb2  # Different resources
        assert cb1 is cb3     # Same resource
    
    def test_should_isolate_failures_between_resources(self):
        options = CircuitBreakerOptions(failure_threshold=2)
        bulkhead = BulkheadCircuitBreaker(options)
        
        def failing_db():
            raise ValueError("DB error")
        
        def working_api():
            return "API success"
        
        db_func = bulkhead.wrap('database', failing_db)
        api_func = bulkhead.wrap('api', working_api)
        
        # Fail database service
        for _ in range(2):
            with pytest.raises(ValueError):
                db_func()
        
        # Database should be open
        db_breaker = bulkhead.get_breaker('database')
        assert db_breaker.get_state() == CircuitBreakerState.OPEN
        
        # API should still work
        api_breaker = bulkhead.get_breaker('api')
        assert api_breaker.get_state() == CircuitBreakerState.CLOSED
        assert api_func() == "API success"
    
    def test_should_get_stats_for_all_resources(self):
        bulkhead = BulkheadCircuitBreaker()
        
        bulkhead.get_breaker('service1')
        bulkhead.get_breaker('service2')
        
        stats = bulkhead.get_stats()
        
        assert 'service1' in stats
        assert 'service2' in stats
        assert stats['service1']['state'] == 'closed'
        assert stats['service2']['state'] == 'closed'

class TestComplexScenarios:
    """Test complex real-world scenarios."""
    
    def test_api_service_resilience(self):
        """Test API service with circuit breaker protection."""
        call_count = 0
        
        def unreliable_api_call():
            nonlocal call_count
            call_count += 1
            
            # Fail first 4 calls, then succeed
            if call_count <= 4:
                raise ConnectionError("Service unavailable")
            return {"status": "success", "data": "API response"}
        
        options = CircuitBreakerOptions(
            failure_threshold=3,
            timeout=0.1,  # Quick recovery for testing
            success_threshold=1
        )
        
        @circuit_breaker(**options.__dict__)
        def api_call():
            return unreliable_api_call()
        
        # First 3 calls should fail and open circuit
        for i in range(3):
            with pytest.raises(ConnectionError):
                api_call()
        
        # Next calls should fail fast (circuit open)
        with pytest.raises(CircuitBreakerOpenError):
            api_call()
        
        # Wait for circuit to go half-open
        time.sleep(0.15)
        
        # Next call should still fail (service still down)
        with pytest.raises(ConnectionError):
            api_call()
        
        # Wait again
        time.sleep(0.15)
        
        # Now service should work and circuit should close
        result = api_call()
        assert result["status"] == "success"
        
        # Subsequent calls should work normally
        result = api_call()
        assert result["status"] == "success"
    
    def test_database_connection_pool_protection(self):
        """Test database connection with circuit breaker."""
        connection_attempts = 0
        
        def get_db_connection():
            nonlocal connection_attempts
            connection_attempts += 1
            
            if connection_attempts <= 4:
                raise ConnectionError("Database connection timeout")
            
            return "db_connection_object"
        
        options = CircuitBreakerOptions(
            failure_threshold=2,
            timeout=0.05,
            failure_exceptions=(ConnectionError,)
        )
        
        protected_connect = circuit_breaker(get_db_connection, **options.__dict__)
        
        # Should fail and open circuit after 2 attempts
        with pytest.raises(ConnectionError):
            protected_connect()
        with pytest.raises(ConnectionError):
            protected_connect()
        
        # Should now fail fast
        with pytest.raises(CircuitBreakerOpenError):
            protected_connect()
        
        # Reset connection_attempts to simulate service recovery
        connection_attempts = 10  # Will succeed now
        
        # Wait for half-open
        time.sleep(0.1)
        
        # Should work and close circuit
        result = protected_connect()
        assert result == "db_connection_object"

class TestPerformanceAndEdgeCases:
    """Test performance and edge cases."""
    
    def test_should_handle_high_frequency_calls(self):
        """Test circuit breaker under high load."""
        cb = CircuitBreaker()
        
        def fast_func(x):
            return x * 2
        
        wrapped = cb(fast_func)
        
        # Make many rapid calls
        for i in range(1000):
            result = wrapped(i)
            assert result == i * 2
        
        assert cb.get_state() == CircuitBreakerState.CLOSED
    
    def test_should_handle_zero_thresholds(self):
        """Test edge case with zero thresholds."""
        options = CircuitBreakerOptions(failure_threshold=0)
        cb = CircuitBreaker(options)
        
        # Should open immediately on any failure
        def failing_func():
            raise ValueError("Error")
        
        wrapped = cb(failing_func)
        
        with pytest.raises(ValueError):
            wrapped()
        
        assert cb.get_state() == CircuitBreakerState.OPEN
    
    def test_should_handle_concurrent_access(self):
        """Test thread safety (basic check)."""
        import threading
        
        cb = CircuitBreaker()
        results = []
        
        def test_func(x):
            time.sleep(0.001)  # Small delay
            return x * 2
        
        wrapped = cb(test_func)
        
        def worker(value):
            result = wrapped(value)
            results.append(result)
        
        # Create multiple threads
        threads = []
        for i in range(10):
            thread = threading.Thread(target=worker, args=(i,))
            threads.append(thread)
            thread.start()
        
        # Wait for all threads
        for thread in threads:
            thread.join()
        
        assert len(results) == 10
        assert sorted(results) == [i * 2 for i in range(10)]
    
    def test_should_handle_very_short_timeouts(self):
        """Test with very short timeout values."""
        options = CircuitBreakerOptions(timeout=0.001)  # 1ms
        cb = CircuitBreaker(options)
        cb.force_open()
        
        # Should transition quickly
        time.sleep(0.002)
        assert cb.get_state() == CircuitBreakerState.HALF_OPEN

class TestProvedRules:
    """Rules proved in Lean (breaker section of proofs/lean/Uncode/Level2.lean), about a model.

    These tests hold this code to them. This version also keeps a time window: a failure
    older than ``failure_timeout`` is forgotten. That window is outside the model.
    """

    @staticmethod
    def _boom():
        raise ValueError("x")

    @staticmethod
    def _try(cb, fn):
        try:
            return cb.call(fn)
        except Exception as error:  # the breaker's own error or the function's
            return error

    def test_enough_failures_in_a_row_open_it_and_fewer_do_not(self):
        for limit in (1, 2, 5):
            cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=limit))
            for _ in range(limit - 1):
                self._try(cb, self._boom)
            assert cb.get_state() == CircuitBreakerState.CLOSED
            self._try(cb, self._boom)
            assert cb.get_state() == CircuitBreakerState.OPEN

    def test_a_success_wipes_the_count(self):
        # Until 24 Nov 2026 this opened the breaker: a success did not reset the count.
        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=2))
        self._try(cb, self._boom)
        self._try(cb, lambda: 1)
        self._try(cb, self._boom)
        assert cb.get_state() == CircuitBreakerState.CLOSED
        assert cb.get_failure_count() == 1

    def test_an_open_breaker_refuses_without_calling(self):
        calls = []
        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=1, timeout=60))
        self._try(cb, self._boom)
        refused = [self._try(cb, lambda: calls.append(1)) for _ in range(3)]
        assert all(isinstance(r, CircuitBreakerOpenError) for r in refused)
        assert calls == []
        assert cb.get_state() == CircuitBreakerState.OPEN

    def test_after_the_wait_a_failed_trial_reopens_and_a_good_one_closes(self):
        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=1, timeout=0.05))
        self._try(cb, self._boom)
        time.sleep(0.07)
        assert isinstance(self._try(cb, self._boom), ValueError)  # the trial ran
        assert cb.get_state() == CircuitBreakerState.OPEN
        time.sleep(0.07)
        assert self._try(cb, lambda: 42) == 42
        assert cb.get_state() == CircuitBreakerState.CLOSED
        assert cb.get_failure_count() == 0

    def test_too_few_good_trials_leave_it_half_open(self):
        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=1, success_threshold=3, timeout=0.03))
        self._try(cb, self._boom)
        time.sleep(0.05)
        self._try(cb, lambda: 1)
        self._try(cb, lambda: 1)
        assert cb.get_state() == CircuitBreakerState.HALF_OPEN
        self._try(cb, lambda: 1)
        assert cb.get_state() == CircuitBreakerState.CLOSED

    def test_reset_closes_it_with_nothing_counted(self):
        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=3))
        self._try(cb, self._boom)
        self._try(cb, self._boom)
        cb.reset()
        assert cb.get_state() == CircuitBreakerState.CLOSED and cb.get_failure_count() == 0
        for _ in range(3):
            self._try(cb, self._boom)
        cb.reset()
        assert cb.get_state() == CircuitBreakerState.CLOSED and cb.get_failure_count() == 0

    def test_a_listener_that_looks_when_it_closes_finds_it_closed_with_nothing_counted(self):
        # Until 25 Dec 2026 the failures were wiped after the listener was told, so a listener
        # that read the state, the count or the stats opened the breaker again: after a good
        # trial and after a reset.
        for close in (lambda cb: self._try(cb, lambda: 1), lambda cb: cb.reset()):
            seen = []
            cb = CircuitBreaker(CircuitBreakerOptions(
                failure_threshold=2, timeout=0.0,
                on_state_change=lambda old, new: seen.append((new, cb.get_state(), cb.get_failure_count()))))
            self._try(cb, self._boom)
            self._try(cb, self._boom)
            close(cb)
            assert seen[-1] == (CircuitBreakerState.CLOSED, CircuitBreakerState.CLOSED, 0)
            assert cb.get_state() == CircuitBreakerState.CLOSED

    def test_good_trials_that_closed_it_are_not_counted_any_more(self):
        # Until 25 Dec 2026 get_stats() of a breaker that good trials had closed still said
        # success_count 2; after a reset it said 0.
        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=1, success_threshold=2, timeout=0.0))
        self._try(cb, self._boom)
        self._try(cb, lambda: 1)
        assert cb.get_stats()["success_count"] == 1
        self._try(cb, lambda: 1)
        stats = cb.get_stats()
        assert (stats["state"], stats["failure_count"], stats["success_count"]) == ("closed", 0, 0)

    def test_a_trial_the_listener_makes_is_the_first_of_its_half_open(self):
        # Until 25 Dec 2026 the good trials of an earlier half-open were wiped after the listener
        # was told, so they still counted for a trial it made.
        def listener(old, new):
            if new == CircuitBreakerState.HALF_OPEN and probing:
                cb.call(lambda: 1)

        probing = False
        cb = CircuitBreaker(CircuitBreakerOptions(
            failure_threshold=1, success_threshold=2, timeout=0.0, on_state_change=listener))
        self._try(cb, self._boom)
        self._try(cb, lambda: 1)  # one good trial of two
        self._try(cb, self._boom)  # open again
        probing = True
        assert cb.get_state() == CircuitBreakerState.HALF_OPEN  # one good trial, the listener's
        self._try(cb, lambda: 1)
        assert cb.get_state() == CircuitBreakerState.CLOSED

    def test_a_trial_that_was_interrupted_is_over(self):
        # Until 25 Dec 2026 a KeyboardInterrupt or SystemExit from a function left the trial marked
        # as running, and every later call was refused, however long one waited. From work that is
        # awaited (the third way below) it did not.
        for error in (KeyboardInterrupt, SystemExit):
            def stop():
                raise error

            async def stop_later():
                raise error

            for run in (lambda: cb.call(stop), lambda: cb.call_async(stop).send(None), lambda: cb.call_async(stop_later).send(None)):
                cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=1, timeout=0.0))
                self._try(cb, self._boom)
                with pytest.raises(error):
                    run()
                assert cb.get_state() == CircuitBreakerState.HALF_OPEN
                assert cb.call(lambda: 7) == 7
                assert cb.get_state() == CircuitBreakerState.CLOSED

    @pytest.mark.asyncio
    async def test_a_plain_function_that_hands_back_async_work_is_counted_when_it_finishes(self):
        # Until 24 Nov 2026 such work counted as a success at once; its failures were never seen.
        async def bad():
            raise ValueError("x")

        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=2))
        wrapped = cb(lambda: bad())
        for _ in range(2):
            with pytest.raises(ValueError):
                await wrapped()
        assert cb.get_state() == CircuitBreakerState.OPEN

        async def good():
            return 7

        cb2 = CircuitBreaker(CircuitBreakerOptions(failure_threshold=1))
        assert await cb2(lambda: good())() == 7

    @pytest.mark.asyncio
    async def test_in_half_open_only_one_trial_runs_at_a_time(self):
        in_flight = [0, 0]

        async def slow():
            in_flight[0] += 1
            in_flight[1] = max(in_flight[1], in_flight[0])
            await asyncio.sleep(0.01)
            in_flight[0] -= 1
            return 1

        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=1, timeout=0.02))
        cb.force_open()
        await asyncio.sleep(0.03)
        results = await asyncio.gather(*(cb.call_async(slow) for _ in range(3)), return_exceptions=True)
        assert in_flight[1] == 1
        assert results.count(1) == 1
        assert sum(isinstance(r, CircuitBreakerOpenError) for r in results) == 2
        assert cb.get_state() == CircuitBreakerState.CLOSED

    @pytest.mark.asyncio
    async def test_a_call_from_before_a_change_of_state_is_not_counted_afterwards(self):
        gate = asyncio.Event()

        async def slow():
            await gate.wait()
            return 1

        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=1, timeout=0.02))
        old = asyncio.ensure_future(cb.call_async(slow))
        await asyncio.sleep(0)
        self._try(cb, self._boom)  # opens
        await asyncio.sleep(0.03)
        assert cb.get_state() == CircuitBreakerState.HALF_OPEN
        gate.set()
        assert await old == 1
        assert cb.get_state() == CircuitBreakerState.HALF_OPEN  # no trial was made

    def test_a_callback_that_raises_changes_neither_the_breaker_nor_the_answer(self):
        def listener(*_):
            raise RuntimeError("listener")

        cb = CircuitBreaker(CircuitBreakerOptions(
            failure_threshold=3, success_threshold=2, timeout=0.02,
            on_state_change=listener, on_success=listener, on_failure=listener))
        up = [False]

        def work():
            if not up[0]:
                raise ValueError("down")
            return "up"

        for _ in range(3):
            with pytest.raises(ValueError, match="down"):
                cb.call(work)
        assert cb.get_state() == CircuitBreakerState.OPEN
        time.sleep(0.03)
        up[0] = True
        assert cb.call(work) == "up" and cb.get_state() == CircuitBreakerState.HALF_OPEN
        assert cb.call(work) == "up" and cb.get_state() == CircuitBreakerState.CLOSED
        assert cb.get_failure_count() == 0
        up[0] = False
        with pytest.raises(ValueError, match="down"):
            cb.call(work)
        assert cb.get_state() == CircuitBreakerState.CLOSED  # one failure of three
        cb.force_open()
        cb.reset()
        assert cb.get_failure_count() == 0

    def _half_open(self):
        cb = CircuitBreaker(CircuitBreakerOptions(failure_threshold=1, success_threshold=2, timeout=0.01))
        cb.force_open()
        time.sleep(0.02)
        return cb

    def test_a_trial_ended_by_an_interrupt_is_over(self):
        cb = self._half_open()

        def interrupted():
            raise KeyboardInterrupt

        with pytest.raises(KeyboardInterrupt):
            cb.call(interrupted)
        assert cb.call(lambda: "next") == "next"

    @pytest.mark.asyncio
    async def test_a_trial_dropped_before_its_first_step_is_over(self):
        cb = self._half_open()
        # A future and not a coroutine: Python warns about a coroutine that never ran, and here
        # that is the point.
        ready = asyncio.get_running_loop().create_future()
        ready.set_result("next")
        task = asyncio.ensure_future(cb.call(lambda: ready))
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        assert await cb.call(lambda: ready) == "next"
        # A trial that is running is not taken for a dropped one.
        gate = asyncio.Event()
        slow = asyncio.ensure_future(cb.call(lambda: gate.wait()))
        for _ in range(2):  # before its first step, and after it
            with pytest.raises(CircuitBreakerOpenError):
                cb.call(lambda: "refused")
            await asyncio.sleep(0)
        gate.set()
        assert await slow is True
        assert cb.get_state() == CircuitBreakerState.CLOSED

    def test_a_trial_whose_work_is_thrown_away_is_over(self):
        class Ready:  # something to wait for that is not a coroutine, as above
            def __await__(self):
                return iter(())

        cb = self._half_open()
        dropped = cb.call(Ready)
        with pytest.raises(CircuitBreakerOpenError):
            cb.call(lambda: "refused")
        dropped.close()
        del dropped
        assert cb.call(lambda: "next") == "next"
