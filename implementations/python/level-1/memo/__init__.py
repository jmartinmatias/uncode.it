"""memo -- Cache results of expensive function calls.

``memo(fn)`` returns a memoized callable with ``.cache`` dict and
``.clear()`` method.  Custom key functions and LRU eviction are supported.

Exports:
    memo(fn, key_fn=..., max_size=None)
    memo_async(fn, key_fn=..., max_size=None)
    MemoizedFunction
    AsyncMemoizedFunction
"""

from __future__ import annotations

import asyncio
import json
import threading
from collections import OrderedDict
from typing import Any, Awaitable, Callable, Optional, TypeVar, Union

__all__ = ["memo", "memo_async", "MemoizedFunction", "AsyncMemoizedFunction"]

A = TypeVar("A")
B = TypeVar("B")


def _default_key_fn(value: Any) -> str:
    """Default cache key: JSON-serialize the input."""
    try:
        return json.dumps(value, sort_keys=True, default=str)
    except (TypeError, ValueError):
        return str(value)


# -- sync memoization --------------------------------------------------------

class MemoizedFunction:
    """Thread-safe memoized wrapper with ``.cache`` and ``.clear()``.

    Attributes:
        cache: The underlying cache mapping (key -> result).
    """

    __slots__ = ("_fn", "_key_fn", "_max_size", "_lock", "cache")

    def __init__(
        self,
        fn: Callable[[A], B],
        key_fn: Callable[[A], str],
        max_size: Optional[int],
    ) -> None:
        self._fn = fn
        self._key_fn = key_fn
        self._max_size = max_size
        self._lock = threading.Lock()
        self.cache: dict[str, B] = OrderedDict() if max_size else {}

    def __call__(self, input_value: A) -> B:
        key = self._key_fn(input_value)
        with self._lock:
            if key in self.cache:
                if self._max_size:
                    self.cache.move_to_end(key)  # type: ignore[union-attr]
                return self.cache[key]

        result = self._fn(input_value)

        with self._lock:
            self.cache[key] = result
            if self._max_size and len(self.cache) > self._max_size:
                self.cache.popitem(last=False)  # type: ignore[union-attr]

        return result

    def clear(self) -> None:
        """Clear the entire cache."""
        with self._lock:
            self.cache.clear()


def memo(
    fn: Callable[[A], B],
    key_fn: Callable[[A], str] = _default_key_fn,
    max_size: Optional[int] = None,
) -> MemoizedFunction:
    """Memoize *fn* -- cache results by input key.

    Args:
        fn: Function to memoize (called only on cache miss).
        key_fn: Derives a hashable cache key from the input.
        max_size: Optional LRU eviction limit.

    Returns:
        A ``MemoizedFunction`` with ``.cache`` and ``.clear()``.
    """
    return MemoizedFunction(fn, key_fn=key_fn, max_size=max_size)


# -- async memoization -------------------------------------------------------

class AsyncMemoizedFunction:
    """Async memoized wrapper -- caches the resolved value, not the coroutine.

    Attributes:
        cache: The underlying cache mapping.
    """

    __slots__ = ("_fn", "_key_fn", "_max_size", "cache")

    def __init__(
        self,
        fn: Union[Callable[[A], B], Callable[[A], Awaitable[B]]],
        key_fn: Callable[[A], str],
        max_size: Optional[int],
    ) -> None:
        self._fn = fn
        self._key_fn = key_fn
        self._max_size = max_size
        self.cache: dict[str, B] = OrderedDict() if max_size else {}

    async def __call__(self, input_value: A) -> B:
        key = self._key_fn(input_value)
        if key in self.cache:
            if self._max_size:
                self.cache.move_to_end(key)  # type: ignore[union-attr]
            return self.cache[key]

        result = (
            await self._fn(input_value)
            if asyncio.iscoroutinefunction(self._fn)
            else self._fn(input_value)
        )

        self.cache[key] = result
        if self._max_size and len(self.cache) > self._max_size:
            self.cache.popitem(last=False)  # type: ignore[union-attr]

        return result

    def clear(self) -> None:
        """Clear the cache."""
        self.cache.clear()


def memo_async(
    fn: Union[Callable[[A], B], Callable[[A], Awaitable[B]]],
    key_fn: Callable[[A], str] = _default_key_fn,
    max_size: Optional[int] = None,
) -> AsyncMemoizedFunction:
    """Async variant of ``memo`` -- caches resolved values.

    Args:
        fn: Sync or async function to memoize.
        key_fn: Cache key derivation function.
        max_size: Optional LRU cache size limit.

    Returns:
        An ``AsyncMemoizedFunction`` with ``.cache`` and ``.clear()``.
    """
    return AsyncMemoizedFunction(fn, key_fn=key_fn, max_size=max_size)
