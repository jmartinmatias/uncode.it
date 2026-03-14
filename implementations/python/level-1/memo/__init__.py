"""
Memo (memoization) primitive.

Cache results of expensive function calls. Given the same input, return the cached
result instead of recomputing. The fundamental "remember" primitive.
"""

from typing import TypeVar, Callable, Any, Optional, Dict, Union, Awaitable
import json
import asyncio
import threading
from collections import OrderedDict

A = TypeVar('A')
B = TypeVar('B')


def _default_key_fn(value: Any) -> str:
    """Default cache key: JSON-serialize the input."""
    try:
        return json.dumps(value, sort_keys=True, default=str)
    except (TypeError, ValueError):
        return str(value)


class MemoizedFunction:
    """
    Wrapper around a memoized function with cache management.

    Attributes:
        cache (dict): The underlying cache store.

    Methods:
        clear(): Clear the entire cache.
        __call__(input): Call the function (from cache if available).
    """

    def __init__(
        self,
        fn: Callable[[A], B],
        key_fn: Callable[[A], str] = _default_key_fn,
        max_size: Optional[int] = None,
    ) -> None:
        self._fn = fn
        self._key_fn = key_fn
        self._max_size = max_size
        self._lock = threading.Lock()
        self.cache: Dict[str, B] = OrderedDict() if max_size else {}

    def __call__(self, input_value: A) -> B:
        key = self._key_fn(input_value)

        with self._lock:
            if key in self.cache:
                if self._max_size:
                    # LRU: move to end (most recently used)
                    self.cache.move_to_end(key)
                return self.cache[key]

        result = self._fn(input_value)

        with self._lock:
            self.cache[key] = result
            if self._max_size and len(self.cache) > self._max_size:
                # LRU eviction: remove least recently used (front of OrderedDict)
                self.cache.popitem(last=False)

        return result

    def clear(self) -> None:
        """Clear the cache."""
        with self._lock:
            self.cache.clear()


def memo(
    fn: Callable[[A], B],
    key_fn: Callable[[A], str] = _default_key_fn,
    max_size: Optional[int] = None,
) -> MemoizedFunction:
    """
    Memoize a function — cache results by input key.

    Args:
        fn: Function to memoize. Called only on cache miss.
        key_fn: Function that produces a cache key from the input.
                Defaults to JSON serialization.
        max_size: Optional max cache size. When exceeded, evicts LRU entry.

    Returns:
        MemoizedFunction with .cache dict and .clear() method.

    Example:
        >>> calls = 0
        >>> def expensive(x):
        ...     global calls; calls += 1; return x * 2
        >>> m = memo(expensive)
        >>> m(5)  # calls expensive → 10, calls=1
        10
        >>> m(5)  # cache hit → 10, calls still 1
        10
        >>> m.cache
        {'5': 10}
        >>> m.clear()
        >>> len(m.cache)
        0
    """
    return MemoizedFunction(fn, key_fn=key_fn, max_size=max_size)


class AsyncMemoizedFunction:
    """Async variant of MemoizedFunction — caches the resolved value, not the promise."""

    def __init__(
        self,
        fn: Union[Callable[[A], B], Callable[[A], Awaitable[B]]],
        key_fn: Callable[[A], str] = _default_key_fn,
        max_size: Optional[int] = None,
    ) -> None:
        self._fn = fn
        self._key_fn = key_fn
        self._max_size = max_size
        self.cache: Dict[str, B] = OrderedDict() if max_size else {}

    async def __call__(self, input_value: A) -> B:
        key = self._key_fn(input_value)

        if key in self.cache:
            if self._max_size:
                self.cache.move_to_end(key)
            return self.cache[key]

        if asyncio.iscoroutinefunction(self._fn):
            result = await self._fn(input_value)
        else:
            result = self._fn(input_value)

        self.cache[key] = result

        if self._max_size and len(self.cache) > self._max_size:
            self.cache.popitem(last=False)

        return result

    def clear(self) -> None:
        """Clear the cache."""
        self.cache.clear()


def memo_async(
    fn: Union[Callable[[A], B], Callable[[A], Awaitable[B]]],
    key_fn: Callable[[A], str] = _default_key_fn,
    max_size: Optional[int] = None,
) -> AsyncMemoizedFunction:
    """
    Async variant of memo — caches resolved values, not promises.

    Args:
        fn: Sync or async function to memoize.
        key_fn: Cache key derivation function.
        max_size: Optional LRU cache size limit.

    Returns:
        AsyncMemoizedFunction with .cache dict and .clear() method.

    Example:
        >>> async def fetch_user(user_id):
        ...     # Simulate DB call
        ...     return {'id': user_id, 'name': 'Alice'}
        >>> cached_fetch = memo_async(fetch_user)
        >>> user = await cached_fetch(42)  # DB call
        >>> user2 = await cached_fetch(42)  # Cache hit, no DB call
        >>> user == user2
        True
    """
    return AsyncMemoizedFunction(fn, key_fn=key_fn, max_size=max_size)


__all__ = [
    'memo',
    'memo_async',
    'MemoizedFunction',
    'AsyncMemoizedFunction',
]
