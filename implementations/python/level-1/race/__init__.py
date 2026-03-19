"""race -- Run async functions concurrently; first to settle wins.

Exports:
    race(*fns)
    race_settled(*fns)    (first *successful* result wins)
"""

from __future__ import annotations

import asyncio
from typing import Any, Awaitable, Callable, TypeVar

__all__ = ["race", "race_settled"]

A = TypeVar("A")
B = TypeVar("B")


def race(*fns: Callable[[A], Awaitable[B]]) -> Callable[[A], Awaitable[B]]:
    """Start all *fns* concurrently; return the result of whichever settles first.

    If the first to settle rejects, the race rejects.  Remaining tasks are
    cancelled to avoid resource leaks (per spec, their results are ignored).

    Args:
        *fns: Async (or sync) functions to race.

    Returns:
        An async function that races all *fns* with the same input.

    Raises:
        TypeError: If no functions are provided.
    """
    if not fns:
        raise TypeError("race() requires at least one function")

    async def _runner(input_value: A) -> B:
        async def _call(fn: Callable[..., Any]) -> B:
            return await fn(input_value) if asyncio.iscoroutinefunction(fn) else fn(input_value)

        tasks = [asyncio.create_task(_call(fn)) for fn in fns]
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)

        for task in pending:
            task.cancel()

        return next(iter(done)).result()

    return _runner


def race_settled(*fns: Callable[[A], Awaitable[B]]) -> Callable[[A], Awaitable[B]]:
    """Like ``race``, but ignores rejections -- waits for first *success*.

    Args:
        *fns: Async (or sync) functions to race.

    Returns:
        An async function returning the first successful result.

    Raises:
        TypeError: If no functions provided.
        Exception: The last error if **all** functions fail.
    """
    if not fns:
        raise TypeError("race_settled() requires at least one function")

    async def _runner(input_value: A) -> B:
        async def _call(fn: Callable[..., Any]) -> B:
            return await fn(input_value) if asyncio.iscoroutinefunction(fn) else fn(input_value)

        tasks = [asyncio.create_task(_call(fn)) for fn in fns]
        pending: set[asyncio.Task[B]] = set(tasks)
        last_exc: BaseException | None = None

        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                exc = task.exception()
                if exc is None:
                    for p in pending:
                        p.cancel()
                    return task.result()
                last_exc = exc

        if last_exc is not None:
            raise last_exc
        raise RuntimeError("race_settled: all functions failed")

    return _runner
