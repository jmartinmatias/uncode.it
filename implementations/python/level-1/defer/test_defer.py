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
