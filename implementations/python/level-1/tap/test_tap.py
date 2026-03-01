"""
Tests for tap (peek) primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import tap, tap_async


class TestTap:
    """Tests for tap (sync)."""

    def test_should_return_original_value_unchanged(self):
        """Should pass value through, ignoring fn return."""
        double_tap = tap(lambda x: x * 2)  # return value ignored
        result = double_tap(5)
        assert result == 5

    def test_should_call_fn_exactly_once(self):
        """Should call fn exactly once per invocation."""
        calls = []
        counter = tap(lambda x: calls.append(x))

        counter(42)
        assert calls == [42]

        counter(99)
        assert calls == [42, 99]

    def test_should_pass_value_to_fn(self):
        """Should pass the original value to fn."""
        received = []
        t = tap(lambda x: received.append(x))
        t("hello")
        assert received == ["hello"]

    def test_should_ignore_fn_return_value(self):
        """fn's return value should be completely ignored."""
        t = tap(lambda x: None)  # returns None
        assert t(7) == 7

        t2 = tap(lambda x: "something completely different")
        assert t2(7) == 7

    def test_should_propagate_fn_exceptions(self):
        """Should re-raise exceptions from fn."""
        def explode(x):
            raise ValueError("tap exploded")

        t = tap(explode)
        with pytest.raises(ValueError, match="tap exploded"):
            t(5)

    def test_should_work_with_any_type(self):
        """Should work with any value type."""
        seen = []
        t = tap(seen.append)

        t(42)
        t("hello")
        t([1, 2, 3])
        t({'a': 1})
        t(None)

        assert seen == [42, "hello", [1, 2, 3], {'a': 1}, None]

    def test_should_be_composable_in_pipeline(self):
        """Should work in a function composition pipeline."""
        log = []

        def pipeline(x):
            # double → log → triple
            doubled = x * 2
            observed = tap(log.append)(doubled)
            tripled = observed * 3
            return tripled

        result = pipeline(5)
        assert result == 30   # 5 * 2 * 3
        assert log == [10]    # logged after doubling

    def test_should_not_mutate_value(self):
        """fn receiving a mutable value should not affect tap's return."""
        original = [1, 2, 3]
        side_effect_list = []

        def observer(lst):
            side_effect_list.extend(lst)

        t = tap(observer)
        result = t(original)
        assert result is original  # Same object returned
        assert result == [1, 2, 3]


class TestTapAsync:
    """Tests for tap_async."""

    @pytest.mark.asyncio
    async def test_should_await_async_fn_and_return_original(self):
        """Should await async fn and return original value."""
        calls = []

        async def async_logger(x):
            await asyncio.sleep(0.001)
            calls.append(x)

        t = tap_async(async_logger)
        result = await t(42)
        assert result == 42
        assert calls == [42]

    @pytest.mark.asyncio
    async def test_should_support_sync_fn_in_async_tap(self):
        """Should work with sync fn in async context."""
        calls = []
        t = tap_async(calls.append)
        result = await t("world")
        assert result == "world"
        assert calls == ["world"]

    @pytest.mark.asyncio
    async def test_should_propagate_async_fn_exceptions(self):
        """Should re-raise exceptions from async fn."""
        async def explode(x):
            raise RuntimeError("async tap exploded")

        t = tap_async(explode)
        with pytest.raises(RuntimeError, match="async tap exploded"):
            await t(5)

    @pytest.mark.asyncio
    async def test_should_call_async_fn_exactly_once(self):
        """Should call async fn exactly once per invocation."""
        calls = []

        async def counter(x):
            calls.append(x)

        t = tap_async(counter)
        await t(1)
        await t(2)
        assert calls == [1, 2]
