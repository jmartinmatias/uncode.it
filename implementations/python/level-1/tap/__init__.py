"""
Tap (peek) primitive.

Execute a side-effect function without altering the data flow.
Observe, log, debug, or trigger effects while the value passes through unchanged.
"""

from typing import TypeVar, Callable, Any, Union, Awaitable
import asyncio

A = TypeVar('A')


def tap(fn: Callable[[A], Any]) -> Callable[[A], A]:
    """
    Create a pass-through function that runs a side-effect and returns the original value.

    Args:
        fn: Side-effect function. Return value is ignored.

    Returns:
        Function that calls fn(value), then returns value unchanged.

    Raises:
        Exception: Re-raises any exception thrown by fn.

    Example:
        >>> log_it = tap(print)
        >>> result = log_it(42)
        42
        >>> result
        42

        >>> # Use in a pipeline
        >>> pipeline = lambda x: tap(lambda v: print(f"Value: {v}"))(x * 2)
    """
    def passer(value: A) -> A:
        fn(value)
        return value

    return passer


def tap_async(
    fn: Union[Callable[[A], Any], Callable[[A], Awaitable[Any]]]
) -> Callable[[A], Awaitable[A]]:
    """
    Async variant of tap — awaits fn, then returns original value.

    Args:
        fn: Sync or async side-effect function. Return value is ignored.

    Returns:
        Async function that awaits fn(value), then returns value unchanged.

    Raises:
        Exception: Re-raises any exception thrown by fn.

    Example:
        >>> async def log_async(v):
        ...     await asyncio.sleep(0.001)
        ...     print(f"Async log: {v}")
        >>> log_tap = tap_async(log_async)
        >>> result = await log_tap(99)
        Async log: 99
        >>> result
        99
    """
    async def async_passer(value: A) -> A:
        if asyncio.iscoroutinefunction(fn):
            await fn(value)
        else:
            fn(value)
        return value

    return async_passer


__all__ = [
    'tap',
    'tap_async',
]
