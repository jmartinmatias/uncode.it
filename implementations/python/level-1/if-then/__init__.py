"""if_then -- Composable conditional execution.

``if_then(predicate, then_branch, else_branch?)`` returns a function that
evaluates the predicate and dispatches to the appropriate branch.

Exports:
    if_then(predicate, then_branch, else_branch=None)
    if_then_async(predicate, then_branch, else_branch=None)
"""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Awaitable, Callable, Optional, TypeVar, Union

__all__ = ["if_then", "if_then_async"]

T = TypeVar("T")
U = TypeVar("U")


def if_then(
    predicate: Callable[[T], bool],
    then_branch: Callable[[T], U],
    else_branch: Optional[Callable[[T], U]] = None,
) -> Callable[[T], Optional[U]]:
    """Create a composable conditional function.

    Args:
        predicate: Returns truthy/falsy for the input.
        then_branch: Called when predicate is truthy.
        else_branch: Called when predicate is falsy (optional).

    Returns:
        A pure function that dispatches to the matching branch, or
        returns ``None`` when no else_branch is given and predicate is falsy.
    """
    if else_branch is not None:
        def _conditional(input_value: T) -> U:
            return then_branch(input_value) if predicate(input_value) else else_branch(input_value)
    else:
        def _conditional(input_value: T) -> Optional[U]:
            return then_branch(input_value) if predicate(input_value) else None

    return _conditional


def if_then_async(
    predicate: Union[Callable[[T], bool], Callable[[T], Awaitable[bool]]],
    then_branch: Union[Callable[[T], U], Callable[[T], Awaitable[U]]],
    else_branch: Optional[Union[Callable[[T], U], Callable[[T], Awaitable[U]]]] = None,
) -> Callable[[T], Awaitable[Optional[U]]]:
    """Async variant of ``if_then``.

    Args:
        predicate: Sync or async predicate.
        then_branch: Sync or async function for the true path.
        else_branch: Sync or async function for the false path (optional).

    Returns:
        An async conditional function.
    """

    async def _call(fn: Callable[..., Any], value: Any) -> Any:
        # Await whatever comes back if it can be awaited. Asking "is fn a coroutine function?"
        # misses a plain function that returns a coroutine (lambda x: check(x)): the un-run
        # coroutine counts as true, so the then-branch was always taken.
        result = fn(value)
        if inspect.isawaitable(result):
            result = await result
        return result

    async def _conditional(input_value: T) -> Optional[U]:
        if await _call(predicate, input_value):
            return await _call(then_branch, input_value)
        if else_branch is not None:
            return await _call(else_branch, input_value)
        return None

    return _conditional
