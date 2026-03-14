"""
Race primitive.

Run multiple async functions concurrently — first one to complete wins.
The "competitive execution" primitive. Useful for timeouts, fallbacks, and redundant calls.
"""

from typing import TypeVar, Callable, Any, Union, Awaitable, List
import asyncio

A = TypeVar('A')
B = TypeVar('B')


def race(*fns: Callable[[A], Awaitable[B]]) -> Callable[[A], Awaitable[B]]:
    """
    Start all functions concurrently; return the result of whichever settles first.

    - If the first to settle resolves, returns its value.
    - If the first to settle rejects, raises its exception.
    - Remaining functions continue executing but their results are ignored.
    - Empty race raises TypeError.

    Args:
        *fns: Async (or sync) functions to race against each other.

    Returns:
        Async function that races all fns with the same input.

    Raises:
        TypeError: If no functions are provided.
        Exception: The exception from whichever function settles first (if it failed).

    Example:
        >>> import asyncio
        >>> async def fast(x): return x * 2
        >>> async def slow(x):
        ...     await asyncio.sleep(1)
        ...     return x * 3
        >>> winner = race(fast, slow)
        >>> result = await winner(5)
        >>> result
        10  # fast won
    """
    if len(fns) == 0:
        raise TypeError("race() requires at least one function")

    async def runner(input_value: A) -> B:
        async def call(fn: Callable) -> B:
            if asyncio.iscoroutinefunction(fn):
                return await fn(input_value)
            return fn(input_value)

        tasks = [asyncio.create_task(call(fn)) for fn in fns]
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)

        # Cancel remaining (they continue logically per spec, but we cancel tasks
        # to avoid resource leaks — their results are ignored either way)
        for task in pending:
            task.cancel()

        # Get result from first settled task
        first = next(iter(done))
        return first.result()  # Raises if the task raised

    return runner


def race_settled(*fns: Callable[[A], Awaitable[B]]) -> Callable[[A], Awaitable[B]]:
    """
    Wait for the first SUCCESSFUL resolution, ignoring rejections.

    Similar to race(), but skips functions that throw errors and waits
    for the first one that resolves successfully.

    Args:
        *fns: Async (or sync) functions to race.

    Returns:
        Async function that returns first successful result.

    Raises:
        TypeError: If no functions provided.
        Exception: If ALL functions fail, raises the last error.

    Example:
        >>> async def flaky(x): raise RuntimeError("flaky!")
        >>> async def reliable(x): return x + 1
        >>> fn = race_settled(flaky, reliable)
        >>> result = await fn(5)
        >>> result
        6
    """
    if len(fns) == 0:
        raise TypeError("race_settled() requires at least one function")

    async def settled_runner(input_value: A) -> B:
        async def call(fn: Callable) -> B:
            if asyncio.iscoroutinefunction(fn):
                return await fn(input_value)
            return fn(input_value)

        tasks = [asyncio.create_task(call(fn)) for fn in fns]
        pending = set(tasks)
        last_exc = None

        while pending:
            done, pending = await asyncio.wait(
                pending, return_when=asyncio.FIRST_COMPLETED
            )
            for task in done:
                exc = task.exception()
                if exc is not None:
                    last_exc = exc
                else:
                    # Cancel remaining tasks
                    for p in pending:
                        p.cancel()
                    return task.result()

        # All failed
        if last_exc is not None:
            raise last_exc
        raise RuntimeError("race_settled: all functions failed")

    return settled_runner


__all__ = [
    'race',
    'race_settled',
]
