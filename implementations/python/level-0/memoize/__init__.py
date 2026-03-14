"""
memoize — Cache results of pure functions.

Single export:
  memoize(fn, options=None) -> memoized version of fn

options (optional dict):
  maxSize : int | None  — max cache entries; evicts LRU when exceeded
                          (default: None = unlimited)
  keyFn   : callable    — custom cache key: (*args) -> hashable
                          (default: args tuple)
"""

from __future__ import annotations

import functools
from collections import OrderedDict
from typing import Any, Callable

__all__ = ["memoize"]


def memoize(fn: Callable, options: dict | None = None) -> Callable:
    """Return a memoized version of *fn*.

    First call with given arguments invokes *fn* and caches the result.
    Subsequent calls with the same arguments return the cached value.

    The returned callable exposes ``cache_info()`` and ``cache_clear()``
    for introspection and manual invalidation on both the LRU and custom
    key paths.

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
        # Fast path: delegate directly to functools.lru_cache.
        cached = functools.lru_cache(maxsize=max_size)(fn)
        # lru_cache already preserves __name__, __doc__ via update_wrapper
        # and exposes cache_info / cache_clear. Return it directly.
        return cached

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

    def cache_info() -> dict[str, int]:
        """Return cache statistics for the custom-key memoized function."""
        return {"size": len(cache), "maxSize": max_size}

    def cache_clear() -> None:
        """Clear the cache for the custom-key memoized function."""
        cache.clear()

    _custom_wrapper.cache_info = cache_info  # type: ignore[attr-defined]
    _custom_wrapper.cache_clear = cache_clear  # type: ignore[attr-defined]
    return _custom_wrapper
