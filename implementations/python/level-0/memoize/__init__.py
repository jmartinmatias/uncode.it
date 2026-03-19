"""memoize -- Cache results of pure functions.

Exports:
    memoize(fn, options=None)  Memoized version of *fn*.

Options (optional dict):
    maxSize  (int | None)   Max cache entries; LRU eviction (default: unlimited).
    keyFn    (callable)     Custom cache-key generator (default: args tuple).

The returned callable exposes ``cache_info()`` and ``cache_clear()``
for introspection and manual invalidation.
"""

from __future__ import annotations

import functools
from collections import OrderedDict
from typing import Any, Callable

__all__ = ["memoize"]


def memoize(
    fn: Callable[..., Any],
    options: dict[str, Any] | None = None,
) -> Callable[..., Any]:
    """Return a memoized version of *fn*.

    Args:
        fn: The pure function to memoize.
        options: Optional config with ``maxSize`` and/or ``keyFn``.

    Returns:
        A callable with the same interface as *fn*, plus
        ``cache_info()`` and ``cache_clear()`` helpers.
    """
    opts = options or {}
    max_size: int | None = opts.get("maxSize")
    key_fn: Callable[..., Any] | None = opts.get("keyFn")

    if key_fn is None:
        # Fast path: delegate to functools.lru_cache.
        cached = functools.lru_cache(maxsize=max_size)(fn)
        return cached

    # Custom key_fn path: OrderedDict provides O(1) LRU via move_to_end.
    cache: OrderedDict[Any, Any] = OrderedDict()

    @functools.wraps(fn)
    def _wrapper(*args: Any) -> Any:
        key = key_fn(*args)
        try:
            value = cache[key]
            cache.move_to_end(key)
            return value
        except KeyError:
            pass
        result = fn(*args)
        cache[key] = result
        if max_size is not None and len(cache) > max_size:
            cache.popitem(last=False)
        return result

    def cache_info() -> dict[str, Any]:
        """Return cache statistics."""
        return {"size": len(cache), "maxSize": max_size}

    def cache_clear() -> None:
        """Clear the entire cache."""
        cache.clear()

    _wrapper.cache_info = cache_info  # type: ignore[attr-defined]
    _wrapper.cache_clear = cache_clear  # type: ignore[attr-defined]
    return _wrapper
