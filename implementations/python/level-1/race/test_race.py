"""
Tests for race primitive.
"""

import pytest
import asyncio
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
            started.append('a done')
            return 'a'

        async def fn_b(x):
            started.append('b')
            await asyncio.sleep(0.05)
            started.append('b done')
            return 'b'

        fn = race(fn_a, fn_b)
        await fn(1)

        # Both started before the first finished. Changed 29 Nov 2026: a wall-clock limit failed on a busy machine.
        assert started[:2] in (['a', 'b'], ['b', 'a'])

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


class TestProvedRules:
    """Spec S6 and S11 to S14: the rules proved in Lean (23 Nov 2026)."""

    @pytest.mark.asyncio
    async def test_s6_the_losers_are_not_cancelled(self):
        finished = []

        async def fast(x):
            await asyncio.sleep(0.01)
            finished.append("fast")
            return "fast"

        async def slow(x):
            await asyncio.sleep(0.05)
            finished.append("slow")
            return "slow"

        assert await race(fast, slow)(1) == "fast"
        assert finished == ["fast"]
        await asyncio.sleep(0.1)
        assert finished == ["fast", "slow"]

    @pytest.mark.asyncio
    async def test_s11_settled_all_fail_gives_the_last_failure_to_arrive(self):
        # The order is fixed by an event, not by two sleeps: on a loaded machine the 5 ms sleep could
        # start more than 25 ms after the 30 ms one and end after it (seen 7 Dec 2026).
        late = ValueError("A")
        b_failed = asyncio.Event()

        async def a(x):
            await b_failed.wait()
            await asyncio.sleep(0)
            raise late

        async def b(x):
            await asyncio.sleep(0)
            b_failed.set()
            raise ValueError("B")

        with pytest.raises(ValueError) as caught:
            await race_settled(a, b)(1)
        assert caught.value is late

    @pytest.mark.asyncio
    async def test_s12_settled_does_not_stop_at_an_early_failure(self):
        async def early(x):
            await asyncio.sleep(0.005)
            raise ValueError("early")

        async def ok(x):
            await asyncio.sleep(0.03)
            return "ok"

        async def late(x):
            await asyncio.sleep(0.05)
            raise ValueError("late")

        assert await race_settled(early, ok, late)(1) == "ok"

    @pytest.mark.asyncio
    async def test_s13_a_plain_function_returning_a_coroutine_is_awaited(self):
        async def slow(x):
            await asyncio.sleep(0.04)
            return "slow"

        async def fast(x):
            await asyncio.sleep(0.005)
            return "fast"

        async def down(x):
            await asyncio.sleep(0.005)
            raise ValueError("down")

        assert await race(lambda x: slow(x), lambda x: fast(x))(1) == "fast"
        assert await race_settled(lambda x: down(x), lambda x: slow(x))(1) == "slow"

    @pytest.mark.asyncio
    async def test_s14_no_success_and_one_that_never_finishes_never_ends(self):
        async def never(x):
            await asyncio.Event().wait()

        async def fails(x):
            await asyncio.sleep(0.005)
            raise ValueError("x")

        waiting = asyncio.ensure_future(race_settled(never, fails)(1))
        done, _ = await asyncio.wait({waiting}, timeout=0.1)
        assert not done
        waiting.cancel()
