"""
memoize — Cache results of pure functions.

Single export:
  memoize(fn, options=None) → memoized version of fn

options (optional dict):
  maxSize : int | None  — max cache entries; evicts LRU when exceeded
                          (default: None = unlimited)
  keyFn   : callable    — custom cache key: (*args) → hashable
                          (default: args tuple)
"""

from __future__ import annotations

import functools
from collections import OrderedDict
from typing import Any, Callable


def memoize(fn: Callable, options: dict | None = None) -> Callable:
    """Return a memoized version of *fn*.

    First call with given arguments invokes *fn* and caches the result.
    Subsequent calls with the same arguments return the cached value.

    Args:
        fn:      The pure function to memoize.
        options: Optional config dict:
                   maxSize (int)      — max cache entries (LRU eviction).
                   keyFn  (callable)  — maps ``*args`` to a hashable key.

    Returns:
        A callable with the same interface as *fn*.
    """
    if options is None:
        options = {}

    max_size: int | None = options.get("maxSize")
    key_fn: Callable | None = options.get("keyFn")

    if key_fn is None:
        # Fast path: functools.lru_cache handles LRU eviction natively.
        cached = functools.lru_cache(maxsize=max_size)(fn)

        @functools.wraps(fn)
        def _lru_wrapper(*args: Any) -> Any:
            return cached(*args)

        _lru_wrapper.cache_info = cached.cache_info  # type: ignore[attr-defined]
        _lru_wrapper.cache_clear = cached.cache_clear  # type: ignore[attr-defined]
        return _lru_wrapper

    # Custom keyFn path: OrderedDict gives O(1) LRU via move_to_end.
    cache: OrderedDict[Any, Any] = OrderedDict()

    @functools.wraps(fn)
    def _custom_wrapper(*args: Any) -> Any:
        key = key_fn(*args)
        if key in cache:
            cache.move_to_end(key)
            return cache[key]
        result = fn(*args)
        cache[key] = result
        if max_size is not None and len(cache) > max_size:
            cache.popitem(last=False)  # evict least-recently-used entry
        return result

    return _custom_wrapper
