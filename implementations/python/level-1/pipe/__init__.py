"""pipe -- Left-to-right function composition.

``pipe(f, g, h)(x)`` is equivalent to ``h(g(f(x)))``.

Exports:
    pipe(*functions)
    pipe_async(*functions)
    compose(*functions)        (right-to-left convenience)
"""

from __future__ import annotations

import asyncio
import inspect
import functools
from typing import Any, Awaitable, Callable, Union

__all__ = ["pipe", "pipe_async", "compose"]


def pipe(*functions: Callable[..., Any]) -> Callable[[Any], Any]:
    """Compose functions left-to-right.

    Args:
        *functions: Functions to chain (output of each feeds the next).

    Returns:
        A single function that threads a value through all steps.
        Empty pipe returns identity; single-function pipe returns that function.
    """
    if not functions:
        return _identity

    if len(functions) == 1:
        return functions[0]

    def _piped(x: Any) -> Any:
        result = x
        for fn in functions:
            result = fn(result)
        return result

    return _piped


async def _settle(value: Any) -> Any:
    """Await whatever came back if it can be awaited. Asking "is fn a coroutine function?" misses a
    plain function that returns a coroutine (lambda x: fetch(x)), whose coroutine was then used
    un-run, as if it were the answer."""
    if inspect.isawaitable(value):
        return await value
    return value


def pipe_async(
    *functions: Union[Callable[..., Any], Callable[..., Awaitable[Any]]],
) -> Callable[[Any], Awaitable[Any]]:
    """Async variant of ``pipe`` -- awaits each step before passing result.

    Args:
        *functions: Sync or async functions to chain.

    Returns:
        An async function that threads a value through all steps.
    """
    if not functions:

        async def _identity_async(x: Any) -> Any:
            return x

        return _identity_async

    if len(functions) == 1:
        fn = functions[0]

        async def _wrapped(x: Any) -> Any:
            return await _settle(fn(x))

        return _wrapped

    async def _piped(x: Any) -> Any:
        result = x
        for fn in functions:
            result = await _settle(fn(result))
        return result

    return _piped


def compose(*functions: Callable[..., Any]) -> Callable[[Any], Any]:
    """Right-to-left function composition (mathematical convention).

    ``compose(f, g)(x)`` is equivalent to ``f(g(x))``.

    Args:
        *functions: Functions to compose right-to-left.

    Returns:
        A composed function.
    """
    return pipe(*reversed(functions))


def _identity(x: Any) -> Any:
    """Identity function -- returns its argument unchanged."""
    return x
