"""
Tests for memo (memoization) primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import memo, memo_async


class TestMemo:
    """Tests for memo (sync memoization)."""

    def test_should_return_function_result(self):
        """Should return the function's result."""
        m = memo(lambda x: x * 2)
        assert m(5) == 10

    def test_should_cache_results_on_first_call(self):
        """Should call function on cache miss and cache result."""
        call_count = [0]

        def expensive(x):
            call_count[0] += 1
            return x * 2

        m = memo(expensive)
        result = m(5)

        assert result == 10
        assert call_count[0] == 1

    def test_should_return_cached_result_on_second_call(self):
        """Should return cached result without calling function again."""
        call_count = [0]

        def expensive(x):
            call_count[0] += 1
            return x * 2

        m = memo(expensive)
        first = m(5)
        second = m(5)

        assert first == 10
        assert second == 10
        assert call_count[0] == 1  # Called only once

    def test_should_cache_separately_for_different_inputs(self):
        """Different inputs should have separate cache entries."""
        call_count = [0]

        def fn(x):
            call_count[0] += 1
            return x * 2

        m = memo(fn)
        m(5)
        m(10)
        m(5)   # Cache hit
        m(10)  # Cache hit

        assert call_count[0] == 2  # Called once per unique input

    def test_should_expose_cache_property(self):
        """Should expose .cache dict for inspection."""
        m = memo(lambda x: x + 1)
        m(5)
        m(10)

        assert len(m.cache) == 2
        assert '5' in m.cache or any(True for k in m.cache if '5' in k)

    def test_should_provide_clear_method(self):
        """Should clear cache via .clear() method."""
        call_count = [0]

        def fn(x):
            call_count[0] += 1
            return x

        m = memo(fn)
        m(1)
        assert call_count[0] == 1
        m.clear()
        assert len(m.cache) == 0

        m(1)  # Should call fn again after clear
        assert call_count[0] == 2

    def test_should_use_custom_key_function(self):
        """Should use custom keyFn for cache key derivation."""
        call_count = [0]

        def fn(user):
            call_count[0] += 1
            return user['name'].upper()

        # Key only on 'id' field
        by_id = memo(fn, key_fn=lambda u: str(u['id']))
        by_id({'id': 1, 'name': 'Alice', 'ts': 100})
        by_id({'id': 1, 'name': 'Alice', 'ts': 999})  # Same id → cache hit

        assert call_count[0] == 1  # Second call was cached

    def test_should_not_call_fn_on_cache_hit(self):
        """fn's side effects should only happen on cache miss."""
        side_effects = []

        def fn(x):
            side_effects.append(x)
            return x

        m = memo(fn)
        m(42)
        m(42)
        m(42)

        assert side_effects == [42]  # Only one side effect

    def test_should_handle_none_result(self):
        """Should cache None as a valid result (not treat as cache miss)."""
        call_count = [0]

        def fn(x):
            call_count[0] += 1
            return None

        m = memo(fn)
        r1 = m(1)
        r2 = m(1)

        assert r1 is None
        assert r2 is None
        assert call_count[0] == 1

    def test_should_handle_lru_eviction_with_max_size(self):
        """Should evict LRU entries when max_size is exceeded."""
        m = memo(lambda x: x, max_size=2)

        m(1)  # cache: {1}
        m(2)  # cache: {1, 2}
        m(3)  # cache: {2, 3} — 1 evicted (LRU)

        assert len(m.cache) == 2
        # Key '1' should be gone
        assert '1' not in m.cache

    def test_should_work_with_dict_input(self):
        """Should handle dict inputs via JSON serialization."""
        call_count = [0]

        def fn(d):
            call_count[0] += 1
            return d.get('value', 0) * 2

        m = memo(fn)
        r1 = m({'value': 5})
        r2 = m({'value': 5})

        assert r1 == 10
        assert r2 == 10
        assert call_count[0] == 1

    def test_should_be_composable(self):
        """Should return a callable for use in pipelines."""
        m = memo(lambda x: x * 3)
        assert callable(m)

        # Use in a manual pipeline
        pipeline = lambda x: m(x) + 1
        assert pipeline(5) == 16


class TestMemoAsync:
    """Tests for memo_async."""

    @pytest.mark.asyncio
    async def test_should_cache_async_resolved_value(self):
        """Should cache the resolved value, not the coroutine."""
        call_count = [0]

        async def async_fn(x):
            call_count[0] += 1
            await asyncio.sleep(0.001)
            return x * 2

        m = memo_async(async_fn)
        r1 = await m(5)
        r2 = await m(5)

        assert r1 == 10
        assert r2 == 10
        assert call_count[0] == 1

    @pytest.mark.asyncio
    async def test_should_support_sync_fn_in_async_memo(self):
        """Should work with sync function in async memo."""
        call_count = [0]

        def sync_fn(x):
            call_count[0] += 1
            return x + 1

        m = memo_async(sync_fn)
        r1 = await m(5)
        r2 = await m(5)

        assert r1 == 6
        assert r2 == 6
        assert call_count[0] == 1

    @pytest.mark.asyncio
    async def test_should_expose_cache_and_clear_for_async(self):
        """Async memo should also expose .cache and .clear()."""
        async def fn(x):
            return x * 2

        m = memo_async(fn)
        await m(3)
        assert len(m.cache) == 1

        m.clear()
        assert len(m.cache) == 0

    @pytest.mark.asyncio
    async def test_should_cache_separately_for_different_inputs_async(self):
        """Different inputs should be cached independently."""
        call_count = [0]

        async def fn(x):
            call_count[0] += 1
            return x

        m = memo_async(fn)
        await m(1)
        await m(2)
        await m(1)  # Cache hit
        await m(2)  # Cache hit

        assert call_count[0] == 2


@pytest.mark.asyncio
async def test_the_async_memo_keeps_max_size_entries():
    # found by a mutation sweep (29 Nov 2026): no test looked at the async version's size limit
    calls = []

    async def double(x):
        calls.append(x)
        return x * 2

    m = memo_async(double, max_size=2)
    for x in (1, 2, 3, 3, 2):
        await m(x)
    assert len(m.cache) == 2 and calls == [1, 2, 3]  # 2 and 3 kept, 1 gone
