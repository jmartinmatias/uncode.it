"""
Split (fan-out) primitive.

Send one input to multiple functions in parallel. Each function receives the same
input independently. The "broadcast" primitive. Inverse of join.
"""

from typing import TypeVar, Callable, List, Any, Tuple, Union, Awaitable
import asyncio

A = TypeVar('A')


def split(*fns: Callable[[A], Any]) -> Callable[[A], List[Any]]:
    """
    Fan-out: send one input to multiple functions, collect results in order.

    Args:
        *fns: Functions to apply to the input. Each receives the same input.

    Returns:
        Function that takes one input and returns a list of results,
        ordered by function position.

    Raises:
        Exception: Re-raises any exception from any function (fail-fast).

    Example:
        >>> double = lambda x: x * 2
        >>> triple = lambda x: x * 3
        >>> negate = lambda x: -x
        >>> fan_out = split(double, triple, negate)
        >>> fan_out(5)
        [10, 15, -5]

        >>> # Empty split
        >>> split()(42)
        []
    """
    def broadcaster(input_value: A) -> List[Any]:
        return [fn(input_value) for fn in fns]

    return broadcaster


async def _run_concurrently(fns: Tuple[Callable, ...], input_value: Any) -> List[Any]:
    """Run all functions concurrently, preserving result order."""
    async def call(fn: Callable, val: Any) -> Any:
        if asyncio.iscoroutinefunction(fn):
            return await fn(val)
        return fn(val)

    results = await asyncio.gather(*[call(fn, input_value) for fn in fns])
    return list(results)


def split_async(*fns: Callable[[A], Any]) -> Callable[[A], Awaitable[List[Any]]]:
    """
    Async fan-out: runs all functions concurrently, awaits all, preserves order.

    Args:
        *fns: Sync or async functions to apply concurrently to the input.

    Returns:
        Async function that takes one input and returns a list of results,
        ordered by function position (not completion time).

    Raises:
        Exception: Re-raises any exception from any function (fail-fast).

    Example:
        >>> async def slow_double(x):
        ...     await asyncio.sleep(0.01)
        ...     return x * 2
        >>> async def fast_triple(x):
        ...     return x * 3
        >>> fan_out = split_async(slow_double, fast_triple)
        >>> result = await fan_out(5)
        >>> print(result)
        [10, 15]
    """
    async def async_broadcaster(input_value: A) -> List[Any]:
        return await _run_concurrently(fns, input_value)

    return async_broadcaster


__all__ = [
    'split',
    'split_async',
]
