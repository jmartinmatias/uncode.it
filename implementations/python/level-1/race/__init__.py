"""race -- Run async functions concurrently; first to settle wins.

Exports:
    race(*fns)
    race_settled(*fns)    (first *successful* result wins)
"""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Awaitable, Callable, TypeVar

__all__ = ["race", "race_settled"]

A = TypeVar("A")
B = TypeVar("B")


# Work that lost a race keeps running (spec: "they are not cancelled"). The event loop only holds
# weak references to tasks, so they are kept here until they finish, and a late failure is read so
# that it is not reported as "never retrieved".
_LOSERS: set = set()


def _let_run(tasks) -> None:
    for task in tasks:
        _LOSERS.add(task)
        task.add_done_callback(_finished)


def _finished(task) -> None:
    _LOSERS.discard(task)
    if not task.cancelled():
        task.exception()


async def _settle(value):
    """Await whatever came back if it can be awaited. Asking "is fn a coroutine function?" misses a
    plain function that returns a coroutine (lambda x: fetch(x)): its coroutine won the race at
    once, un-run, as a success."""
    if inspect.isawaitable(value):
        return await value
    return value


def race(*fns: Callable[[A], Awaitable[B]]) -> Callable[[A], Awaitable[B]]:
    """Start all *fns* concurrently; return the result of whichever settles first.

    If the first to settle rejects, the race rejects.  The others are not
    cancelled: they keep running and their results are ignored (spec, S6).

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
            return await _settle(fn(input_value))

        tasks = [asyncio.create_task(_call(fn)) for fn in fns]
        done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        _let_run(pending)
        # Several can finish in the same instant: the one listed first wins, every time.
        winner = next(task for task in tasks if task in done)
        _let_run(task for task in done if task is not winner)
        return winner.result()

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
        # Failures in the order they arrive. Two that land between two looks of the loop below come
        # back from ``asyncio.wait`` together, and their place in ``fns`` says nothing about which
        # was last (7 Dec 2026).
        arrived: list[BaseException] = []

        async def _call(fn: Callable[..., Any]) -> B:
            try:
                return await _settle(fn(input_value))
            except Exception as exc:
                arrived.append(exc)
                raise

        tasks = [asyncio.create_task(_call(fn)) for fn in fns]
        pending: set[asyncio.Task[B]] = set(tasks)
        last_exc: BaseException | None = None

        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for task in (t for t in tasks if t in done):
                exc = task.exception()
                if exc is None:
                    _let_run(pending)
                    return task.result()
                last_exc = exc
        if arrived:
            last_exc = arrived[-1]

        if last_exc is not None:
            raise last_exc
        raise RuntimeError("race_settled: all functions failed")

    return _runner
