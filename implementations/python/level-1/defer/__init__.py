"""defer -- Schedule a function for later execution.

Returns an awaitable promise and a cancel handle.  If cancelled before
execution, the promise raises ``DeferCancelledError``.

Exports:
    defer(fn, delay_ms=0)
    defer_with_value(fn, value, delay_ms=0)
    DeferredResult
    DeferCancelledError
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Generic, TypeVar

__all__ = ["defer", "defer_with_value", "DeferredResult", "DeferCancelledError"]

A = TypeVar("A")


class DeferCancelledError(Exception):
    """Raised when a deferred execution is cancelled before it runs."""


@dataclass(frozen=True, slots=True)
class DeferredResult:
    """Result of ``defer()`` containing the scheduled promise and a cancel handle.

    Attributes:
        promise: Awaitable that resolves with *fn*'s return value, or
                 raises ``DeferCancelledError`` if cancelled.
        cancel: Callable that prevents *fn* from executing if not yet run.
    """

    promise: Awaitable[Any]
    cancel: Callable[[], None]


def defer(fn: Callable[[], A], delay_ms: float = 0) -> DeferredResult:
    """Schedule *fn* for execution after *delay_ms* milliseconds.

    Args:
        fn: Zero-argument function to execute.
        delay_ms: Delay before execution (default 0 -- next tick).

    Returns:
        A ``DeferredResult`` with an awaitable ``promise`` and a ``cancel``
        callable.
    """
    cancelled = False

    async def _promise() -> A:
        nonlocal cancelled
        await asyncio.sleep(delay_ms / 1000.0)
        if cancelled:
            raise DeferCancelledError("Deferred execution was cancelled")
        return fn()

    def _cancel() -> None:
        nonlocal cancelled
        cancelled = True

    return DeferredResult(promise=_promise(), cancel=_cancel)


def defer_with_value(
    fn: Callable[[A], Any],
    value: A,
    delay_ms: float = 0,
) -> DeferredResult:
    """Convenience: defer *fn* called with a specific *value*.

    Args:
        fn: Single-argument function.
        value: Argument to pass to *fn*.
        delay_ms: Delay in milliseconds.

    Returns:
        A ``DeferredResult``.
    """
    return defer(lambda: fn(value), delay_ms=delay_ms)
