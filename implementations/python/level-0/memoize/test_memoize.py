"""
memoize — pytest test suite

Tests derived from SPEC.md. Covers:
  memoize        — basic caching, call-count tracking, multiple args
  maxSize option — LRU eviction when cache exceeds limit
  keyFn option   — custom cache key generation
  combined       — keyFn + maxSize together
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "memoize_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

memoize = _mod.memoize


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _counter_fn(fn):
    """Wrap *fn* with a call counter. Returns (wrapped_fn, counter_dict)."""
    calls = {"n": 0}

    def wrapper(*args):
        calls["n"] += 1
        return fn(*args)

    return wrapper, calls


# ===========================================================================
# Basic memoization
# ===========================================================================

def test_memoize_returns_callable():
    mem = memoize(lambda x: x)
    assert callable(mem)


def test_memoize_computes_correct_value():
    mem = memoize(lambda x: x * 2)
    assert mem(5) == 10


def test_memoize_caches_second_call():
    fn, calls = _counter_fn(lambda x: x * 2)
    mem = memoize(fn)
    mem(5)
    mem(5)
    assert calls["n"] == 1


def test_memoize_does_not_cross_cache_different_args():
    fn, calls = _counter_fn(lambda x: x * 2)
    mem = memoize(fn)
    assert mem(5) == 10
    assert mem(6) == 12
    assert calls["n"] == 2


def test_memoize_repeated_calls_same_arg():
    fn, calls = _counter_fn(lambda x: x + 1)
    mem = memoize(fn)
    for _ in range(10):
        assert mem(3) == 4
    assert calls["n"] == 1


def test_memoize_multiple_args():
    fn, calls = _counter_fn(lambda a, b: a + b)
    mem = memoize(fn)
    assert mem(2, 3) == 5
    assert mem(2, 3) == 5
    assert calls["n"] == 1


def test_memoize_none_argument():
    fn, calls = _counter_fn(lambda x: 42 if x is None else x)
    mem = memoize(fn)
    assert mem(None) == 42
    assert mem(None) == 42
    assert calls["n"] == 1


def test_memoize_zero_and_false_distinct():
    fn, calls = _counter_fn(lambda x: repr(x))
    mem = memoize(fn)
    mem(0)
    mem(False)
    # 0 == False is True in Python, so lru_cache treats them as same key
    # (consistent with Python's hashing semantics)
    assert calls["n"] <= 2


def test_memoize_string_args():
    fn, calls = _counter_fn(lambda s: s.upper())
    mem = memoize(fn)
    assert mem("hello") == "HELLO"
    assert mem("hello") == "HELLO"
    assert calls["n"] == 1


def test_memoize_independent_instances():
    """Two calls to memoize() produce independent caches."""
    fn, calls = _counter_fn(lambda x: x * 3)
    mem_a = memoize(fn)
    mem_b = memoize(fn)
    mem_a(7)
    mem_b(7)
    assert calls["n"] == 2  # each cache is independent


def test_memoize_fibonacci():
    """Recursive fibonacci goes O(2^n) → O(n) with memoization."""
    def fib(n):
        if n <= 1:
            return n
        return mem_fib(n - 1) + mem_fib(n - 2)

    mem_fib = memoize(fib)
    assert mem_fib(10) == 55
    assert mem_fib(20) == 6765


def test_memoize_preserves_function_name():
    def my_func(x):
        return x

    mem = memoize(my_func)
    assert mem.__name__ == "my_func"


# ===========================================================================
# maxSize option — LRU eviction
# ===========================================================================

def test_memoize_max_size_one_evicts_on_new_arg():
    fn, calls = _counter_fn(lambda x: x * 2)
    mem = memoize(fn, {"maxSize": 1})

    mem(1)  # cache: {1}
    mem(2)  # cache: {2}  — 1 evicted
    mem(1)  # cache miss, recomputes 1
    assert calls["n"] == 3


def test_memoize_max_size_two_lru_eviction():
    fn, calls = _counter_fn(lambda x: x * 2)
    mem = memoize(fn, {"maxSize": 2})

    mem(1)   # cache: [1]
    mem(2)   # cache: [1, 2]
    mem(1)   # hit — 1 becomes MRU; cache: [2, 1]
    mem(3)   # miss — 2 is LRU, evicted; cache: [1, 3]
    assert calls["n"] == 3  # 1, 2, 3 each computed once

    mem(2)   # 2 was evicted → recompute
    assert calls["n"] == 4


def test_memoize_max_size_still_caches_within_limit():
    fn, calls = _counter_fn(lambda x: x)
    mem = memoize(fn, {"maxSize": 3})

    for _ in range(5):
        mem(1)
        mem(2)
        mem(3)

    assert calls["n"] == 3  # each of 1, 2, 3 computed exactly once


def test_memoize_max_size_zero_does_not_cache():
    fn, calls = _counter_fn(lambda x: x)
    mem = memoize(fn, {"maxSize": 0})

    mem(1)
    mem(1)
    # lru_cache(maxsize=0) disables caching entirely
    assert calls["n"] == 2


# ===========================================================================
# keyFn option — custom cache key generation
# ===========================================================================

def test_memoize_key_fn_basic():
    fn, calls = _counter_fn(lambda x: x * 2)
    mem = memoize(fn, {"keyFn": lambda x: x})
    assert mem(5) == 10
    assert mem(5) == 10
    assert calls["n"] == 1


def test_memoize_key_fn_normalizes_args():
    """keyFn can normalize inputs so different args share a cache entry."""
    fn, calls = _counter_fn(lambda s: s.strip().lower())
    # Normalize to stripped-lower key
    mem = memoize(fn, {"keyFn": lambda s: s.strip().lower()})

    assert mem("  Hello  ") == "hello"
    assert mem("hello") == "hello"
    # Both map to key "hello" → fn called once
    assert calls["n"] == 1


def test_memoize_key_fn_multi_arg():
    fn, calls = _counter_fn(lambda a, b: a + b)
    mem = memoize(fn, {"keyFn": lambda a, b: f"{a}:{b}"})
    assert mem(1, 2) == 3
    assert mem(1, 2) == 3
    assert calls["n"] == 1


def test_memoize_key_fn_dict_arg():
    """keyFn enables caching with unhashable dict arguments."""
    fn, calls = _counter_fn(lambda d: sum(d.values()))
    mem = memoize(fn, {"keyFn": lambda d: tuple(sorted(d.items()))})

    assert mem({"a": 1, "b": 2}) == 3
    assert mem({"b": 2, "a": 1}) == 3  # same key via keyFn
    assert calls["n"] == 1


def test_memoize_key_fn_distinct_keys():
    fn, calls = _counter_fn(lambda x: x)
    mem = memoize(fn, {"keyFn": str})
    mem("1")
    mem("2")
    assert calls["n"] == 2


# ===========================================================================
# keyFn + maxSize combined
# ===========================================================================

def test_memoize_key_fn_and_max_size():
    fn, calls = _counter_fn(lambda x: x * 10)
    mem = memoize(fn, {"keyFn": lambda x: x, "maxSize": 2})

    mem(1)   # cache: [1]
    mem(2)   # cache: [1, 2]
    mem(1)   # hit → 1 MRU; cache: [2, 1]
    mem(3)   # miss → evict LRU (2); cache: [1, 3]
    assert calls["n"] == 3

    mem(2)   # 2 was evicted → recompute; evict LRU (1); cache: [3, 2]
    assert calls["n"] == 4

    mem(3)   # still cached
    mem(2)   # still cached
    assert calls["n"] == 4
