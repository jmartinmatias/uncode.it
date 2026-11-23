"""fallback -- Try functions in order; return the first success.

Unlike ``retry`` (which repeats the same function), ``fallback`` tries
*different* functions.  The first one that succeeds wins.

Exports:
    fallback(*fns)
    fallback_async(*fns)
"""

from __future__ import annotations

import inspect
from typing import Any, Awaitable, Callable, TypeVar, Union

__all__ = ["fallback", "fallback_async"]

A = TypeVar("A")
B = TypeVar("B")


def fallback(*fns: Callable[[A], B]) -> Callable[[A], B]:
    """Create a function that tries each *fn* in order with the same input.

    Args:
        *fns: One or more functions to try.

    Returns:
        A callable that returns the first successful result.

    Raises:
        TypeError: If no functions are provided.
        Exception: The **last** error if all functions fail.
    """
    if not fns:
        raise TypeError("fallback() requires at least one function")

    if len(fns) == 1:
        return fns[0]

    def _runner(input_value: A) -> B:
        last_error: Exception | None = None
        for fn in fns:
            try:
                return fn(input_value)
            except Exception as exc:
                last_error = exc
        raise last_error  # type: ignore[misc]

    return _runner


def fallback_async(
    *fns: Callable[[A], Union[B, Awaitable[B]]],
) -> Callable[[A], Awaitable[B]]:
    """Async variant of ``fallback``.

    Args:
        *fns: Sync or async functions to try in order.

    Returns:
        An async callable returning the first successful result.

    Raises:
        TypeError: If no functions are provided.
        Exception: The **last** error if all functions fail.
    """
    if not fns:
        raise TypeError("fallback_async() requires at least one function")

    async def _runner(input_value: A) -> B:
        last_error: Exception | None = None
        for fn in fns:
            try:
                # Await whatever comes back if it can be awaited. Asking "is fn a coroutine function?"
                # misses a plain function that returns a coroutine (lambda x: fetch(x)): its coroutine
                # was handed back un-run, as a success, and the next function was never tried.
                result = fn(input_value)
                if inspect.isawaitable(result):
                    result = await result
                return result
            except Exception as exc:
                last_error = exc
        raise last_error  # type: ignore[misc]

    return _runner
