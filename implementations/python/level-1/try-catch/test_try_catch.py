"""
Tests for try-catch primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import try_catch, try_catch_async


class TestTryCatch:
    """Tests for try_catch (sync)."""

    def test_should_return_fn_result_when_successful(self):
        """Should return fn's result when fn doesn't raise."""
        safe = try_catch(lambda x: x * 2, lambda err, x: -1)
        assert safe(5) == 10

    def test_should_call_handler_on_exception(self):
        """Should call handler when fn raises."""
        def fail(x):
            raise ValueError("boom")

        safe = try_catch(fail, lambda err, x: "recovered")
        assert safe(5) == "recovered"

    def test_should_pass_error_and_input_to_handler(self):
        """Handler should receive both the error and the original input."""
        received = []

        def fail(x):
            raise RuntimeError("fail")

        def handler(err, x):
            received.append((type(err).__name__, x))
            return "handled"

        safe = try_catch(fail, handler)
        safe(42)

        assert received == [("RuntimeError", 42)]

    def test_should_not_swallow_errors_silently(self):
        """Handler is always explicit — there is no silent suppression."""
        # Handler receives the error, so it's always visible
        errors_seen = []

        safe = try_catch(
            lambda x: 1 / x,
            lambda err, x: errors_seen.append(str(err)) or 0,
        )
        safe(0)  # Division by zero
        assert len(errors_seen) == 1
        assert "division by zero" in errors_seen[0]

    def test_should_propagate_handler_exceptions(self):
        """If the handler itself raises, that error propagates."""
        def fail(x):
            raise ValueError("primary error")

        def handler_also_fails(err, x):
            raise RuntimeError("handler error")

        safe = try_catch(fail, handler_also_fails)

        with pytest.raises(RuntimeError, match="handler error"):
            safe(5)

    def test_should_be_composable(self):
        """Should return a plain callable for use in pipelines."""
        safe = try_catch(lambda x: int(x), lambda err, x: 0)
        assert callable(safe)

        # Works in a pipeline
        pipeline = lambda vals: [safe(v) for v in vals]
        result = pipeline(["1", "two", "3", "four", "5"])
        assert result == [1, 0, 3, 0, 5]

    @pytest.mark.parametrize("input_val,expected", [
        ("42", 42),
        ("3.14", None),  # int() of float string fails
        ("hello", None),
    ])
    def test_should_handle_various_inputs(self, input_val, expected):
        """Should handle various inputs correctly."""
        safe = try_catch(
            lambda s: int(s),
            lambda err, s: None,
        )
        assert safe(input_val) == expected

    def test_should_work_with_complex_recovery(self):
        """Handler should be able to use input for context-aware recovery."""
        def lookup(data):
            return data['required_key']

        def recover_with_context(err, data):
            return data.get('fallback', 'unknown')

        safe = try_catch(lookup, recover_with_context)

        assert safe({'required_key': 'found'}) == 'found'
        assert safe({'fallback': 'plan_b'}) == 'plan_b'
        assert safe({}) == 'unknown'

    def test_should_not_call_handler_on_success(self):
        """Handler should never be called if fn succeeds."""
        handler_called = [False]

        def handler(err, x):
            handler_called[0] = True
            return "handled"

        safe = try_catch(lambda x: x + 1, handler)
        safe(5)

        assert not handler_called[0]

    def test_handler_result_is_returned_transparently(self):
        """Handler's return value is passed through as-is."""
        handler_result = {'recovered': True, 'value': 99}
        safe = try_catch(
            lambda x: 1 / 0,
            lambda err, x: handler_result,
        )
        result = safe(1)
        assert result is handler_result


class TestTryCatchAsync:
    """Tests for try_catch_async."""

    @pytest.mark.asyncio
    async def test_should_return_async_fn_result_on_success(self):
        """Should return async fn's result when it succeeds."""
        async def fn(x):
            return x * 2

        safe = try_catch_async(fn, lambda err, x: -1)
        result = await safe(5)
        assert result == 10

    @pytest.mark.asyncio
    async def test_should_call_handler_when_async_fn_raises(self):
        """Should call handler when async fn raises."""
        async def fail(x):
            raise ValueError("async boom")

        safe = try_catch_async(fail, lambda err, x: f"recovered: {x}")
        result = await safe(42)
        assert result == "recovered: 42"

    @pytest.mark.asyncio
    async def test_should_support_async_handler(self):
        """Should support async handler functions."""
        async def fail(x):
            raise RuntimeError("async fail")

        async def async_handler(err, x):
            await asyncio.sleep(0.001)
            return f"async handled: {x}"

        safe = try_catch_async(fail, async_handler)
        result = await safe(7)
        assert result == "async handled: 7"

    @pytest.mark.asyncio
    async def test_should_propagate_async_handler_exceptions(self):
        """Should propagate errors raised by the async handler."""
        async def fail(x):
            raise ValueError("primary")

        async def handler_fails(err, x):
            raise RuntimeError("handler also failed")

        safe = try_catch_async(fail, handler_fails)

        with pytest.raises(RuntimeError, match="handler also failed"):
            await safe(5)

    @pytest.mark.asyncio
    async def test_should_support_sync_fn_in_async_variant(self):
        """Should work with sync fn in async context."""
        def sync_fail(x):
            raise TypeError("sync error")

        safe = try_catch_async(sync_fail, lambda err, x: "sync recovered")
        result = await safe(1)
        assert result == "sync recovered"

    @pytest.mark.asyncio
    async def test_should_pass_error_and_input_to_async_handler(self):
        """Async handler should receive both error and original input."""
        received = []

        async def fail(x):
            raise ValueError("oops")

        async def handler(err, x):
            received.append((str(err), x))
            return None

        safe = try_catch_async(fail, handler)
        await safe(99)

        assert received == [("oops", 99)]


class TestProvedRules:
    """Spec S12 to S14: the rules proved in Lean (23 Nov 2026)."""

    def test_s12_the_handler_runs_once_on_failure_and_never_on_success(self):
        handled = []

        def fn(x):
            if x < 0:
                raise ValueError("neg")
            return x

        guarded = try_catch(fn, lambda e, x: handled.append(1) or -1)
        assert guarded(-5) == -1 and len(handled) == 1
        assert guarded(5) == 5 and len(handled) == 1

    def test_s13_a_handler_that_passes_the_error_on_changes_nothing(self):
        boom = ValueError("boom")

        def fn(x):
            raise boom

        def rethrow(e, x):
            raise e

        with pytest.raises(ValueError) as caught:
            try_catch(fn, rethrow)(1)
        assert caught.value is boom

    def test_s14_a_plain_function_returning_a_coroutine_reaches_the_handler(self):
        async def down(x):
            raise ValueError("primary down")

        async def handle(e, x):
            return "handled:" + str(e)

        result = asyncio.run(try_catch_async(lambda x: down(x), lambda e, x: handle(e, x))("in"))
        assert result == "handled:primary down"
