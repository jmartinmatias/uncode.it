"""
Tests for race primitive.
"""

import pytest
import asyncio
import time
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import race, race_settled


class TestRace:
    """Tests for race."""

    @pytest.mark.asyncio
    async def test_should_return_first_to_resolve(self):
        """Should return the result of whichever async function finishes first."""
        async def fast(x):
            return x * 2

        async def slow(x):
            await asyncio.sleep(0.1)
            return x * 3

        fn = race(fast, slow)
        result = await fn(5)
        assert result == 10  # fast won

    @pytest.mark.asyncio
    async def test_should_run_all_functions_concurrently(self):
        """All functions start concurrently, not sequentially."""
        started = []

        async def fn_a(x):
            started.append('a')
            await asyncio.sleep(0.05)
            return 'a'

        async def fn_b(x):
            started.append('b')
            await asyncio.sleep(0.05)
            return 'b'

        start = time.monotonic()
        fn = race(fn_a, fn_b)
        await fn(1)
        elapsed = time.monotonic() - start

        assert 'a' in started and 'b' in started
        assert elapsed < 0.1  # Both started, race finished ~50ms (not 100ms)

    @pytest.mark.asyncio
    async def test_should_reject_if_first_to_settle_is_a_failure(self):
        """If fastest function raises, race raises that error."""
        async def fast_fail(x):
            raise RuntimeError("fast failure")

        async def slow_success(x):
            await asyncio.sleep(0.05)
            return x

        fn = race(fast_fail, slow_success)

        with pytest.raises(RuntimeError, match="fast failure"):
            await fn(5)

    @pytest.mark.asyncio
    async def test_should_raise_type_error_with_no_functions(self):
        """Empty race raises TypeError."""
        with pytest.raises(TypeError):
            race()

    @pytest.mark.asyncio
    async def test_should_work_with_single_function(self):
        """Single function race is equivalent to calling it directly."""
        async def only_one(x):
            return x + 1

        fn = race(only_one)
        result = await fn(5)
        assert result == 6

    @pytest.mark.asyncio
    async def test_should_pass_same_input_to_all_functions(self):
        """Each function receives the same input."""
        received = []

        async def fn_a(x):
            received.append(('a', x))
            return x

        async def fn_b(x):
            received.append(('b', x))
            await asyncio.sleep(0.01)
            return x

        fn = race(fn_a, fn_b)
        await fn(42)

        inputs = [v for _, v in received]
        assert all(v == 42 for v in inputs)

    @pytest.mark.asyncio
    async def test_should_be_composable(self):
        """race() should return a plain async function, pipeable."""
        async def primary(x):
            return x * 2

        async def backup(x):
            await asyncio.sleep(0.1)
            return x * 3

        fn = race(primary, backup)
        assert callable(fn)
        result = await fn(7)
        assert result == 14

    @pytest.mark.asyncio
    async def test_should_support_sync_functions(self):
        """Should handle sync functions in race context."""
        async def async_slow(x):
            await asyncio.sleep(0.05)
            return x * 2

        def sync_fn(x):
            return x + 1

        fn = race(sync_fn, async_slow)
        result = await fn(5)
        assert result == 6  # sync_fn runs immediately


class TestRaceSettled:
    """Tests for race_settled (first success wins)."""

    @pytest.mark.asyncio
    async def test_should_return_first_success_ignoring_failures(self):
        """Should skip failures and return first successful result."""
        async def flaky(x):
            raise RuntimeError("flaky!")

        async def reliable(x):
            return x + 1

        fn = race_settled(flaky, reliable)
        result = await fn(5)
        assert result == 6

    @pytest.mark.asyncio
    async def test_should_raise_when_all_fail(self):
        """Should raise when every function fails."""
        async def fn1(x): raise ValueError("fail 1")
        async def fn2(x): raise RuntimeError("fail 2")

        fn = race_settled(fn1, fn2)

        with pytest.raises(Exception):
            await fn(1)

    @pytest.mark.asyncio
    async def test_should_raise_type_error_with_no_functions(self):
        """Empty race_settled raises TypeError."""
        with pytest.raises(TypeError):
            race_settled()

    @pytest.mark.asyncio
    async def test_should_return_success_even_if_failures_occur_first(self):
        """Should return success even when some functions fail."""
        async def always_fails(x): raise ValueError("nope")
        async def always_succeeds(x): return x * 10

        fn = race_settled(always_fails, always_succeeds)
        result = await fn(3)
        assert result == 30
