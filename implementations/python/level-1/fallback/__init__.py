"""
Fallback primitive.

Try the primary function; if it fails, try alternatives in order. Unlike retry
(which repeats the same function), fallback tries different functions. The first
one that succeeds wins.
"""

from typing import TypeVar, Callable, Any, Optional, Union, Awaitable
import asyncio

A = TypeVar('A')
B = TypeVar('B')


def fallback(*fns: Callable[[A], B]) -> Callable[[A], B]:
    """
    Try each function in order; return the first successful result.

    Args:
        *fns: Functions to try in order, each called with the same input.

    Returns:
        Function that tries each fn, returning the first success.

    Raises:
        TypeError: If no functions are provided.
        Exception: The LAST error if all functions fail.

    Example:
        >>> def primary(x): raise ValueError("primary failed")
        >>> def secondary(x): return x * 2
        >>> def tertiary(x): return x * 3
        >>> safe = fallback(primary, secondary, tertiary)
        >>> safe(5)
        10  # secondary succeeded

        >>> all_fail = fallback(
        ...     lambda x: (_ for _ in ()).throw(RuntimeError("a")),
        ...     lambda x: (_ for _ in ()).throw(RuntimeError("b")),
        ... )
        >>> all_fail(1)  # raises RuntimeError("b") — last error
    """
    if len(fns) == 0:
        raise TypeError("fallback() requires at least one function")

    def runner(input_value: A) -> B:
        last_error: Optional[Exception] = None

        for fn in fns:
            try:
                return fn(input_value)
            except Exception as exc:
                last_error = exc
                # Continue to next fallback

        raise last_error

    return runner


def fallback_async(*fns: Callable[[A], Union[B, Awaitable[B]]]) -> Callable[[A], Awaitable[B]]:
    """
    Async variant of fallback — handles coroutine-returning functions.

    Args:
        *fns: Sync or async functions to try in order.

    Returns:
        Async function that tries each fn, returning the first success.

    Raises:
        TypeError: If no functions are provided.
        Exception: The LAST error if all functions fail.

    Example:
        >>> async def slow_primary(x):
        ...     raise ConnectionError("DB down")
        >>> async def fast_cache(x):
        ...     return x * 2
        >>> safe = fallback_async(slow_primary, fast_cache)
        >>> result = await safe(5)
        >>> print(result)  # 10
    """
    if len(fns) == 0:
        raise TypeError("fallback_async() requires at least one function")

    async def async_runner(input_value: A) -> B:
        last_error: Optional[Exception] = None

        for fn in fns:
            try:
                if asyncio.iscoroutinefunction(fn):
                    result = await fn(input_value)
                else:
                    result = fn(input_value)
                return result
            except Exception as exc:
                last_error = exc

        raise last_error

    return async_runner


__all__ = [
    'fallback',
    'fallback_async',
]
