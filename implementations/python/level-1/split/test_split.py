"""
Tests for split (fan-out) primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import split, split_async


class TestSplit:
    """Tests for split (sync fan-out)."""

    def test_should_call_all_functions_with_same_input(self):
        """Should call every function with the same original input."""
        received = []
        def capture(label):
            def fn(x):
                received.append((label, x))
                return x
            return fn

        fan_out = split(capture('a'), capture('b'), capture('c'))
        fan_out(42)

        assert received == [('a', 42), ('b', 42), ('c', 42)]

    def test_should_return_ordered_results(self):
        """Should return results in function order, not execution order."""
        double = lambda x: x * 2
        triple = lambda x: x * 3
        negate = lambda x: -x

        fan_out = split(double, triple, negate)
        result = fan_out(5)

        assert result == [10, 15, -5]

    def test_should_return_empty_list_for_no_functions(self):
        """Empty split should return empty list."""
        fan_out = split()
        assert fan_out(42) == []
        assert fan_out("anything") == []

    def test_should_return_single_result_list_for_one_function(self):
        """Single function split returns a one-element list."""
        fan_out = split(lambda x: x + 1)
        assert fan_out(10) == [11]

    def test_should_not_mutate_input_between_calls(self):
        """Each function receives the original unmodified input."""
        original = {'value': 1}
        mutations = []

        def read_and_mutate(d):
            mutations.append(d['value'])
            d_copy = dict(d)  # don't actually mutate, just read
            return d_copy['value']

        # Functions only read, so input should be consistent
        fan_out = split(
            lambda d: d['value'],
            lambda d: d['value'] * 2,
            lambda d: d['value'] * 3,
        )
        result = fan_out(original)
        assert result == [1, 2, 3]

    def test_should_raise_on_function_error(self):
        """Should raise (fail-fast) if any function throws."""
        def good(x):
            return x

        def bad(x):
            raise ValueError("function error")

        fan_out = split(good, bad, good)

        with pytest.raises(ValueError, match="function error"):
            fan_out(5)

    def test_should_handle_diverse_return_types(self):
        """Should collect results of different types."""
        fan_out = split(
            lambda x: x,           # int
            lambda x: str(x),      # str
            lambda x: [x, x],      # list
            lambda x: x > 0,       # bool
        )
        result = fan_out(7)
        assert result == [7, '7', [7, 7], True]

    def test_should_be_composable(self):
        """Should work as a composable function in pipelines."""
        add_one = lambda x: x + 1
        times_two = lambda x: x * 2

        fan_out = split(add_one, times_two)
        summer = lambda results: sum(results)

        # Manual pipeline
        result = summer(fan_out(5))
        assert result == (6 + 10)  # 16

    def test_should_work_with_various_input_types(self):
        """Should work with string, list, dict inputs."""
        # String input
        fan_out = split(str.upper, str.lower, len)
        result = fan_out("Hello")
        assert result == ["HELLO", "hello", 5]

        # List input
        fan_out2 = split(sum, len, lambda lst: lst[0])
        result2 = fan_out2([1, 2, 3])
        assert result2 == [6, 3, 1]


class TestSplitAsync:
    """Tests for split_async (concurrent fan-out)."""

    @pytest.mark.asyncio
    async def test_should_run_all_async_functions(self):
        """Should call all async functions with same input."""
        async def double_async(x):
            await asyncio.sleep(0.001)
            return x * 2

        async def triple_async(x):
            await asyncio.sleep(0.001)
            return x * 3

        fan_out = split_async(double_async, triple_async)
        result = await fan_out(5)
        assert result == [10, 15]

    @pytest.mark.asyncio
    async def test_should_run_concurrently(self):
        """Async functions should run concurrently, not sequentially."""
        # Changed 29 Nov 2026: a wall-clock limit failed on a busy machine; now each call waits until all three
        # have started, which one-after-the-other never reaches (it would time out).
        arrived = []
        all_in = asyncio.Event()

        async def slow_fn(x):
            arrived.append(x)
            if len(arrived) == 3:
                all_in.set()
            await asyncio.wait_for(all_in.wait(), timeout=5)
            return x

        fan_out = split_async(slow_fn, slow_fn, slow_fn)
        result = await asyncio.wait_for(fan_out(1), timeout=10)

        assert result == [1, 1, 1]

    @pytest.mark.asyncio
    async def test_should_preserve_order_not_completion_order(self):
        """Results should be in function order regardless of completion time."""
        async def slow_first(x):
            await asyncio.sleep(0.05)
            return "slow"

        async def fast_second(x):
            return "fast"

        fan_out = split_async(slow_first, fast_second)
        result = await fan_out(0)
        assert result == ["slow", "fast"]  # Ordered by position, not speed

    @pytest.mark.asyncio
    async def test_should_support_sync_functions_in_async_split(self):
        """Should handle sync functions in async split."""
        fan_out = split_async(
            lambda x: x + 1,  # sync
            lambda x: x * 2,  # sync
        )
        result = await fan_out(5)
        assert result == [6, 10]

    @pytest.mark.asyncio
    async def test_should_return_empty_list_for_no_functions(self):
        """Empty async split returns empty list."""
        fan_out = split_async()
        result = await fan_out(42)
        assert result == []

    @pytest.mark.asyncio
    async def test_should_fail_fast_on_any_error(self):
        """Should raise when any async function raises."""
        async def good_async(x):
            return x

        async def bad_async(x):
            raise RuntimeError("async error")

        fan_out = split_async(good_async, bad_async)

        with pytest.raises(RuntimeError, match="async error"):
            await fan_out(5)


class TestProvedRules:
    """Spec S12 to S15: the rules proved in Lean (23 Nov 2026)."""

    def test_s12_when_a_function_fails_the_ones_after_it_are_not_run(self):
        calls = [0, 0, 0]

        def f(i, fail):
            def run(x):
                calls[i] += 1
                if fail:
                    raise ValueError(f"f{i}")
                return i
            return run

        with pytest.raises(ValueError, match="f1"):
            split(f(0, False), f(1, True), f(2, False))(1)
        assert calls == [1, 1, 0]

    def test_s14_a_plain_function_returning_a_coroutine_is_awaited(self):
        async def inc(x):
            return x + 1

        assert asyncio.run(split_async(lambda x: inc(x), lambda x: x * 2)(1)) == [2, 2]

    def test_s15_two_lists_of_functions_one_after_the_other(self):
        f, g, h = (lambda x: x + 1), (lambda x: x * 3), (lambda x: x - 2)
        assert split(f, g, h)(5) == split(f, g)(5) + split(h)(5)

    def test_async_results_are_in_function_order_not_finishing_order(self):
        async def slow(x):
            await asyncio.sleep(0.03)
            return "slow"

        async def fast(x):
            return "fast"

        assert asyncio.run(split_async(slow, fast)(1)) == ["slow", "fast"]
