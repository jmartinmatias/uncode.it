"""try_catch -- Structured error capture and recovery.

Wraps a function so failures are caught and transformed via a handler
rather than propagated.  The handler receives both the error and the
original input for context-aware recovery.

Exports:
    try_catch(fn, handler)
    try_catch_async(fn, handler)
"""

from __future__ import annotations

import inspect
from typing import Any, Awaitable, Callable, TypeVar, Union

__all__ = ["try_catch", "try_catch_async"]

A = TypeVar("A")
B = TypeVar("B")
C = TypeVar("C")


def try_catch(
    fn: Callable[[A], B],
    handler: Callable[[Exception, A], C],
) -> Callable[[A], Union[B, C]]:
    """Wrap *fn* with error recovery.

    On success returns ``fn(input)``.  On failure returns
    ``handler(error, input)``.  If the handler itself raises, that
    error propagates unhandled.

    Args:
        fn: Primary function (may raise).
        handler: Recovery function ``(error, original_input) -> fallback``.

    Returns:
        A composable, pipeline-friendly function.
    """

    def _guarded(input_value: A) -> Union[B, C]:
        try:
            return fn(input_value)
        except Exception as exc:
            return handler(exc, input_value)

    return _guarded


def try_catch_async(
    fn: Union[Callable[[A], B], Callable[[A], Awaitable[B]]],
    handler: Union[
        Callable[[Exception, A], C],
        Callable[[Exception, A], Awaitable[C]],
    ],
) -> Callable[[A], Awaitable[Union[B, C]]]:
    """Async variant of ``try_catch``.

    Args:
        fn: Sync or async primary function.
        handler: Sync or async recovery function.

    Returns:
        An async composable function.
    """

    async def _guarded(input_value: A) -> Union[B, C]:
        # Await whatever comes back if it can be awaited, for fn and for the handler. A plain
        # function that returns a coroutine (lambda x: fetch(x)) used to be handed back un-run:
        # its failure then happened outside this guard and the handler never saw it.
        try:
            result = fn(input_value)
            if inspect.isawaitable(result):
                result = await result
            return result
        except Exception as exc:
            recovered = handler(exc, input_value)
            if inspect.isawaitable(recovered):
                recovered = await recovered
            return recovered

    return _guarded
