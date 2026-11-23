"""
Tests for fallback primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import fallback, fallback_async


class TestFallback:
    """Tests for sync fallback."""

    def test_should_return_primary_result_when_it_succeeds(self):
        """Should return first function's result without trying others."""
        called = []

        def primary(x):
            called.append('primary')
            return x * 2

        def secondary(x):
            called.append('secondary')
            return x * 3

        fn = fallback(primary, secondary)
        result = fn(5)

        assert result == 10
        assert called == ['primary']  # secondary never called

    def test_should_try_next_fn_when_primary_fails(self):
        """Should fall through to secondary when primary throws."""
        def primary(x):
            raise ValueError("primary failed")

        def secondary(x):
            return x * 2

        fn = fallback(primary, secondary)
        result = fn(5)
        assert result == 10

    def test_should_try_all_fns_in_order(self):
        """Should try each function in order until one succeeds."""
        order = []

        def fn1(x):
            order.append(1)
            raise RuntimeError("fn1 failed")

        def fn2(x):
            order.append(2)
            raise RuntimeError("fn2 failed")

        def fn3(x):
            order.append(3)
            return x + 100

        fn = fallback(fn1, fn2, fn3)
        result = fn(5)

        assert result == 105
        assert order == [1, 2, 3]

    def test_should_stop_at_first_success(self):
        """Should not call functions after first success."""
        called = []

        def fn1(x): called.append(1); raise RuntimeError()
        def fn2(x): called.append(2); return x
        def fn3(x): called.append(3); return x * 99

        fn = fallback(fn1, fn2, fn3)
        fn(5)

        assert called == [1, 2]  # fn3 never called

    def test_should_raise_last_error_when_all_fail(self):
        """Should raise the LAST error, not the first."""
        def fn1(x): raise ValueError("first error")
        def fn2(x): raise RuntimeError("last error")

        fn = fallback(fn1, fn2)

        with pytest.raises(RuntimeError, match="last error"):
            fn(5)

    def test_should_raise_type_error_with_no_functions(self):
        """Should raise TypeError when no functions provided."""
        with pytest.raises(TypeError):
            fallback()

    def test_should_work_with_single_function(self):
        """Single function fallback is equivalent to calling it directly."""
        fn = fallback(lambda x: x * 2)
        assert fn(5) == 10

    def test_should_call_each_fn_with_same_original_input(self):
        """Each function should receive the same original input."""
        received = []

        def fn1(x):
            received.append(('fn1', x))
            raise RuntimeError()

        def fn2(x):
            received.append(('fn2', x))
            return x

        fn = fallback(fn1, fn2)
        fn(42)

        assert received == [('fn1', 42), ('fn2', 42)]

    def test_should_be_composable(self):
        """Should return a plain function that is pipeable."""
        from_cache = fallback(
            lambda x: x['from_db'],    # will fail if no 'from_db' key
            lambda x: x.get('cached', 0),
        )
        result = from_cache({'cached': 42})
        assert result == 42

    @pytest.mark.parametrize("input_val,expected", [
        (1, "one"),
        (2, "two"),
        (3, "default"),
    ])
    def test_should_chain_specialized_handlers(self, input_val, expected):
        """Should chain functions that handle specific values."""
        def handle_one(x):
            if x != 1: raise ValueError()
            return "one"

        def handle_two(x):
            if x != 2: raise ValueError()
            return "two"

        def default_handler(x):
            return "default"

        fn = fallback(handle_one, handle_two, default_handler)
        assert fn(input_val) == expected


class TestFallbackAsync:
    """Tests for async fallback."""

    @pytest.mark.asyncio
    async def test_should_return_first_async_success(self):
        """Should return result of first async function that succeeds."""
        async def primary(x):
            return x * 2

        async def secondary(x):
            return x * 3

        fn = fallback_async(primary, secondary)
        result = await fn(5)
        assert result == 10

    @pytest.mark.asyncio
    async def test_should_fall_through_on_async_failure(self):
        """Should try next when async function throws."""
        async def primary(x):
            raise ConnectionError("DB down")

        async def secondary(x):
            return x * 2

        fn = fallback_async(primary, secondary)
        result = await fn(5)
        assert result == 10

    @pytest.mark.asyncio
    async def test_should_raise_last_error_when_all_async_fail(self):
        """Should raise last error when all async functions fail."""
        async def fn1(x): raise ValueError("error 1")
        async def fn2(x): raise RuntimeError("error 2")

        fn = fallback_async(fn1, fn2)

        with pytest.raises(RuntimeError, match="error 2"):
            await fn(1)

    @pytest.mark.asyncio
    async def test_should_support_sync_fns_in_async_fallback(self):
        """Should handle sync functions inside async fallback."""
        def sync_primary(x):
            raise ValueError("sync failed")

        def sync_secondary(x):
            return x + 1

        fn = fallback_async(sync_primary, sync_secondary)
        result = await fn(5)
        assert result == 6

    @pytest.mark.asyncio
    async def test_should_raise_type_error_with_no_functions(self):
        """Should raise TypeError when no functions provided."""
        with pytest.raises(TypeError):
            fallback_async()


class TestProvedRules:
    """Spec S13 to S15: the rules proved in Lean (23 Nov 2026)."""

    def test_s13_each_function_at_most_once_and_none_after_the_first_success(self):
        calls = [0, 0, 0, 0]

        def f(i, ok):
            def run(x):
                calls[i] += 1
                if not ok:
                    raise ValueError(f"e{i}")
                return f"{x}{i}"
            return run

        assert fallback(f(0, False), f(1, False), f(2, True), f(3, True))("v") == "v2"
        assert calls == [1, 1, 1, 0]

    @pytest.mark.parametrize("empty", [None, 0, False, ""])
    def test_s14_an_empty_result_is_a_success(self, empty):
        ran = []
        result = fallback(lambda x: empty, lambda x: ran.append(1) or "backup")(1)
        assert result is empty and not ran

    def test_s15_a_plain_function_returning_a_coroutine_is_awaited(self):
        async def down(x):
            raise ValueError("primary down")

        async def backup(x):
            return "backup:" + x

        result = asyncio.run(fallback_async(lambda x: down(x), lambda x: backup(x))("in"))
        assert result == "backup:in"
