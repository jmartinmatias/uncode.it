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


def _start(fns, input_value):
    """Start every function at once. Gives the tasks, and a list that fills with the places in ``fns``
    of those that finished, in the order they did. ``asyncio.wait`` gives together all that finished
    between two looks of the loop (a program busy for a moment is enough), so it cannot say which was
    first or last. (When a function gives back a Task or Future, the race hears of its end one turn of
    the loop later.) The list holds places, not tasks: a loser that never ends holds the list, and would
    keep the result of the winner with it. Every task is kept from the start, not only once the race is
    won: a timeout around the race can end it before that (25 Dec 2026)."""
    arrived: list[int] = []

    async def _call(place: int, fn: Callable[..., Any]) -> Any:
        try:
            return await _settle(fn(input_value))
        finally:
            arrived.append(place)

    tasks = [asyncio.create_task(_call(place, fn)) for place, fn in enumerate(fns)]
    for task in tasks:
        _LOSERS.add(task)
        task.add_done_callback(_finished)
    return tasks, arrived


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
        tasks, arrived = _start(fns, input_value)
        await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
        return tasks[arrived[0]].result()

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
        tasks, arrived = _start(fns, input_value)
        pending: set[asyncio.Task[B]] = set(tasks)
        while pending:
            _, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for task in [tasks[place] for place in arrived]:
                # A function whose own work was cancelled has failed like any other.
                if not task.cancelled() and task.exception() is None:
                    return task.result()
        return tasks[arrived[-1]].result()  # it raises: all have failed, and this one last

    return _runner
