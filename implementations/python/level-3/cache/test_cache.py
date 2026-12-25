"""
Tests for cache — Level 3 Python primitive.
"""

from __future__ import annotations

import sys
import os
import time

import pytest

import importlib.util as _importlib_util

# Load this module's __init__.py by file path to avoid naming conflicts when tests run together
_HERE = os.path.dirname(os.path.abspath(__file__))
_INIT_PATH = os.path.join(_HERE, '__init__.py')
_SPEC = _importlib_util.spec_from_file_location('cache_l3', _INIT_PATH)
_cache_mod = _importlib_util.module_from_spec(_SPEC)
sys.modules['cache_l3'] = _cache_mod
_SPEC.loader.exec_module(_cache_mod)

Cache = _cache_mod.Cache
create_cache = _cache_mod.create_cache
some = _cache_mod.some
NOTHING = _cache_mod.NOTHING
is_some = _cache_mod.is_some
is_nothing = _cache_mod.is_nothing


# ─── Basic set / get ─────────────────────────────────────────────────────────

class TestBasicOperations:
    def test_set_and_get_returns_some(self):
        cache = create_cache()
        cache.set('x', 42)
        result = cache.get('x')
        assert is_some(result)
        assert result.value == 42

    def test_get_missing_key_returns_nothing(self):
        cache = create_cache()
        result = cache.get('missing')
        assert is_nothing(result)

    def test_has_returns_true_for_present(self):
        cache = create_cache()
        cache.set('a', 'hello')
        assert cache.has('a') is True
        assert cache.has('b') is False

    def test_delete_removes_entry(self):
        cache = create_cache()
        cache.set('k', 1)
        deleted = cache.delete('k')
        assert deleted is True
        assert is_nothing(cache.get('k'))

    def test_delete_returns_false_for_missing(self):
        cache = create_cache()
        assert cache.delete('nope') is False

    def test_clear_empties_cache(self):
        cache = create_cache()
        cache.set('a', 1)
        cache.set('b', 2)
        cache.clear()
        assert cache.size() == 0

    def test_size_returns_entry_count(self):
        cache = create_cache()
        cache.set('a', 1)
        cache.set('b', 2)
        cache.set('c', 3)
        assert cache.size() == 3

    def test_keys_returns_all_keys(self):
        cache = create_cache()
        cache.set('x', 10)
        cache.set('y', 20)
        assert sorted(cache.keys()) == ['x', 'y']

    def test_entries_returns_key_value_pairs(self):
        cache = create_cache()
        cache.set('a', 1)
        cache.set('b', 2)
        entries = sorted(cache.entries())
        assert entries == [('a', 1), ('b', 2)]

    def test_set_overwrites_existing_entry(self):
        cache = create_cache()
        cache.set('k', 1)
        cache.set('k', 99)
        r = cache.get('k')
        assert is_some(r) and r.value == 99


# ─── TTL ────────────────────────────────────────────────────────────────────

class TestTTL:
    def test_get_returns_nothing_after_ttl_expires(self):
        cache = create_cache(ttl_ms=50)
        cache.set('temp', 'value')
        time.sleep(0.08)
        result = cache.get('temp')
        assert is_nothing(result)

    def test_per_entry_ttl_overrides_default(self):
        cache = create_cache(ttl_ms=5000)
        cache.set('short', 'value', ttl_ms=50)
        time.sleep(0.08)
        assert is_nothing(cache.get('short'))

    def test_entry_still_valid_before_ttl(self):
        cache = create_cache(ttl_ms=500)
        cache.set('k', 'v')
        assert is_some(cache.get('k'))

    def test_has_returns_false_after_ttl_expires(self):
        cache = create_cache(ttl_ms=50)
        cache.set('temp', 1)
        time.sleep(0.08)
        assert cache.has('temp') is False


# ─── LRU eviction ───────────────────────────────────────────────────────────

class TestLRUEviction:
    def test_lru_eviction_removes_oldest_entry_at_capacity(self):
        cache = create_cache(max_size=3)
        cache.set('a', 1)
        cache.set('b', 2)
        cache.set('c', 3)
        # Access 'a' and 'b' to make 'c' the LRU
        cache.get('a')
        cache.get('b')
        # Adding 'd' should evict 'c' (LRU)
        cache.set('d', 4)
        assert cache.has('c') is False
        assert cache.has('a') is True
        assert cache.has('b') is True
        assert cache.has('d') is True

    def test_recently_used_entry_not_evicted(self):
        cache = create_cache(max_size=2)
        cache.set('a', 1)
        cache.set('b', 2)
        cache.get('a')   # 'a' is now MRU, 'b' is LRU
        cache.set('c', 3)   # should evict 'b'
        assert cache.has('a') is True
        assert cache.has('b') is False
        assert cache.has('c') is True

    def test_set_update_refreshes_lru_position(self):
        cache = create_cache(max_size=2)
        cache.set('a', 1)
        cache.set('b', 2)
        cache.set('a', 10)  # updating 'a' makes it MRU
        cache.set('c', 3)   # should evict 'b', not 'a'
        assert cache.has('a') is True
        assert cache.has('b') is False
        assert cache.has('c') is True


# ─── wrap() ──────────────────────────────────────────────────────────────────

class TestWrap:
    @pytest.mark.asyncio
    async def test_wrap_caches_async_function_result(self):
        calls = [0]
        cache = create_cache()

        async def fetch_user(user_id: str) -> str:
            calls[0] += 1
            return f'user-{user_id}'

        wrapped = cache.wrap(fetch_user)
        r1 = await wrapped('42')
        r2 = await wrapped('42')
        assert r1 == 'user-42'
        assert r2 == 'user-42'
        assert calls[0] == 1

    def test_wrap_caches_sync_function_result(self):
        calls = [0]
        cache = create_cache()

        def compute(n: int) -> int:
            calls[0] += 1
            return n * 2

        wrapped = cache.wrap(compute)
        assert wrapped(5) == 10
        assert wrapped(5) == 10
        assert calls[0] == 1

    @pytest.mark.asyncio
    async def test_wrap_uses_custom_key_fn(self):
        calls = [0]
        cache = create_cache()

        async def add(a: int, b: int) -> int:
            calls[0] += 1
            return a + b

        wrapped = cache.wrap(add, key_fn=lambda a, b: f'{a}+{b}')
        await wrapped(1, 2)
        await wrapped(1, 2)
        assert calls[0] == 1

    @pytest.mark.asyncio
    async def test_wrap_calls_fn_again_for_different_keys(self):
        calls = [0]
        cache = create_cache()

        async def fetch(k: str) -> str:
            calls[0] += 1
            return k

        wrapped = cache.wrap(fetch)
        await wrapped('a')
        await wrapped('b')
        assert calls[0] == 2

    # Until 25 Dec 2026 the default key was str(args[0]), and one fixed word when every argument was
    # given by name: each of these answered the second caller with the first caller's result.
    def test_wrap_tells_arguments_given_by_name_apart(self):
        wrapped = create_cache().wrap(lambda user_id, lang='en': f'user-{user_id}')
        assert wrapped(user_id=1) == 'user-1'
        assert wrapped(user_id=2) == 'user-2'
        assert wrapped(lang='es', user_id=3) == 'user-3'

    def test_wrap_takes_the_same_argument_by_place_and_by_name_as_one(self):
        calls = []

        def fetch(user_id):
            calls.append(user_id)
            return user_id

        wrapped = create_cache().wrap(fetch)
        assert [wrapped(1), wrapped(user_id=1)] == [1, 1]
        assert calls == [1]

    def test_wrap_tells_values_with_the_same_text_apart(self):
        class User:
            def __init__(self, name):
                self.name = name

            def __str__(self):
                return 'a user'

        wrapped = create_cache().wrap(lambda x: x.name if isinstance(x, User) else type(x).__name__)
        assert [wrapped(1), wrapped('1')] == ['int', 'str']
        assert [wrapped(User('ann')), wrapped(User('bob'))] == ['ann', 'bob']

    def test_wrap_of_a_function_without_a_first_argument_by_place(self):
        calls = []

        def decorated(*args, **kwargs):  # what a decorator without functools.wraps leaves
            calls.append(kwargs)
            return f"user-{kwargs.get('user_id')}"

        wrapped = create_cache().wrap(decorated)
        assert [wrapped(user_id=1), wrapped(user_id=2), wrapped(user_id=1)] == ['user-1', 'user-2', 'user-1']
        assert len(calls) == 2
        by_name = create_cache().wrap(lambda *, lang='en', user_id: f'user-{user_id}')
        assert [by_name(user_id=1), by_name(user_id=2)] == ['user-1', 'user-2']
        assert [wrapped(), wrapped()] == ['user-None', 'user-None'] and len(calls) == 3

    def test_wrap_does_not_cache_what_cannot_be_a_key(self):
        numbers = [1]
        wrapped = create_cache().wrap(lambda items: sum(items))
        assert wrapped(numbers) == 1
        numbers.append(2)
        assert wrapped(numbers) == 3
        assert create_cache().wrap(lambda items: sum(items), key_fn=tuple)(numbers) == 3

    def test_wrap_lets_a_wrong_call_fail_as_the_function_does(self):
        with pytest.raises(TypeError, match="argument 'user'"):
            create_cache().wrap(lambda user_id: user_id)(user=1)

    @pytest.mark.asyncio
    async def test_wrap_of_a_plain_function_that_gives_a_coroutine(self):
        calls = []

        async def fetch(user_id):
            calls.append(user_id)
            return f'user-{user_id}'

        wrapped = create_cache().wrap(lambda user_id: fetch(user_id))
        assert [await wrapped(1), await wrapped(1), await wrapped(2)] == ['user-1', 'user-1', 'user-2']
        assert calls == [1, 2]


# ─── Events ──────────────────────────────────────────────────────────────────

class TestEvents:
    def test_hit_event_fires_on_cache_hit(self):
        hits = []
        cache = create_cache()
        cache.on('hit', lambda data: hits.append(data['key']))
        cache.set('k', 1)
        cache.get('k')
        assert hits == ['k']

    def test_miss_event_fires_on_cache_miss(self):
        misses = []
        cache = create_cache()
        cache.on('miss', lambda data: misses.append(data['key']))
        cache.get('absent')
        assert misses == ['absent']

    def test_set_event_fires_when_value_stored(self):
        sets = []
        cache = create_cache()
        cache.on('set', lambda data: sets.append((data['key'], data['value'])))
        cache.set('z', 99)
        assert sets == [('z', 99)]

    def test_evict_event_fires_on_lru_eviction(self):
        evicted = []
        cache = create_cache(max_size=2)
        cache.on('evict', lambda data: evicted.append(data['key']))
        cache.set('a', 1)
        cache.set('b', 2)
        cache.set('c', 3)   # evicts 'a'
        assert evicted == ['a']

    def test_expire_event_fires_on_lazy_ttl_expiry(self):
        expired = []
        cache = create_cache(ttl_ms=50)
        cache.on('expire', lambda data: expired.append(data['key']))
        cache.set('temp', 1)
        time.sleep(0.08)
        cache.get('temp')   # triggers lazy expiry
        assert expired == ['temp']

    def test_on_returns_unsubscribe_fn(self):
        hits = []
        cache = create_cache()
        unsub = cache.on('hit', lambda data: hits.append(data['key']))
        cache.set('k', 1)
        cache.get('k')
        unsub()
        cache.get('k')   # should not fire after unsub
        assert hits == ['k']
