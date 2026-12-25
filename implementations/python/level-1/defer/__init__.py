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
import inspect
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Generator, Optional, TypeVar

__all__ = ["defer", "defer_with_value", "DeferredResult", "DeferCancelledError"]

A = TypeVar("A")


class DeferCancelledError(Exception):
    """Raised when a deferred execution is cancelled before it runs."""


class _Promise:
    """The awaitable half of a deferred call. It can be awaited any number of times.

    The timer starts when ``defer`` is called, if an event loop is running then. Outside a
    running loop there is nothing to start it on, so it starts at the first ``await``.
    """

    __slots__ = ("_fn", "_delay_s", "_future", "_handle", "_cancelled", "_started")

    def __init__(self, fn: Callable[[], Any], delay_s: Optional[float]) -> None:
        self._fn = fn
        self._delay_s = delay_s
        self._future: Optional[asyncio.Future[Any]] = None
        self._handle: Optional[asyncio.TimerHandle] = None
        self._cancelled = False
        self._started = False  # fn has been called: from here on a cancel changes nothing
        try:
            self._start(asyncio.get_running_loop())
        except RuntimeError:
            pass

    def _start(self, loop: asyncio.AbstractEventLoop) -> None:
        self._future = loop.create_future()
        if self._delay_s is not None:
            self._handle = loop.call_later(self._delay_s, self._run)

    def _run(self) -> None:
        future = self._future
        if future is None or future.done():
            return
        self._started = True
        try:
            result = self._fn()
        except asyncio.CancelledError:
            # Not an Exception: it went past the line below, and the promise was never settled.
            future.cancel()
            return
        except (KeyboardInterrupt, SystemExit):
            raise  # these end the program
        except BaseException as error:  # the function's own error, unchanged
            if isinstance(error, StopIteration):
                # Nothing that is awaited can raise this one. A future refuses it, and before
                # Python 3.13 it did so with an error of its own, so the promise never settled.
                stopped, error = error, RuntimeError("the deferred function raised StopIteration")
                error.__cause__ = stopped
            future.set_exception(error)
            return
        if inspect.isawaitable(result):
            # A function that returns something to wait for: wait for it, as a promise would.
            asyncio.ensure_future(result).add_done_callback(self._adopt)
        else:
            future.set_result(result)

    def _adopt(self, task: "asyncio.Future[Any]") -> None:
        future = self._future
        if future is None or future.done():
            return
        if task.cancelled():
            future.cancel()
        elif task.exception() is not None:
            future.set_exception(task.exception())  # type: ignore[arg-type]
        else:
            future.set_result(task.result())

    def cancel(self) -> None:
        if self._started:
            return  # "cancelled" is said only when fn did not run, also while its async work goes on
        if self._handle is not None:
            self._handle.cancel()
            self._handle = None
        future = self._future
        if future is None:
            self._cancelled = True
        elif not future.done():
            future.set_exception(DeferCancelledError("Deferred execution was cancelled"))
            # The caller may only have wanted to stop the work: do not log an error that
            # was "never retrieved" when nobody awaits a cancelled call.
            future.exception()

    def close(self) -> None:
        """Give up on a call that will never be awaited. Same as cancel."""
        self.cancel()

    def __await__(self) -> Generator[Any, None, Any]:
        if self._future is None:
            if self._cancelled:
                raise DeferCancelledError("Deferred execution was cancelled")
            self._start(asyncio.get_running_loop())
        assert self._future is not None
        # Whoever stops waiting (asyncio.wait_for, a cancelled task) gives up its own wait only.
        # Without the shield it cancelled the future itself: fn then never ran, and everyone else
        # who awaited the promise was told it had been cancelled.
        return asyncio.shield(self._future).__await__()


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


def _clean_delay(delay_ms: Any) -> Optional[float]:
    """Seconds to wait; 0 for a delay that is no number or below zero; None for 'never'."""
    if isinstance(delay_ms, bool) or not isinstance(delay_ms, (int, float)) or delay_ms != delay_ms or delay_ms < 0:
        return 0.0
    return None if delay_ms == float("inf") else delay_ms / 1000.0


def defer(fn: Callable[[], A], delay_ms: float = 0) -> DeferredResult:
    """Schedule *fn* for execution after *delay_ms* milliseconds.

    Args:
        fn: Zero-argument function to execute. If it returns an awaitable, that is awaited.
        delay_ms: Delay before execution (default 0 -- next tick). Not a number, or below
            zero, counts as 0. Infinite never runs; it can only be cancelled.

    Returns:
        A ``DeferredResult`` with an awaitable ``promise`` and a ``cancel``
        callable.

    Rules proved in Lean (``defer`` section of proofs/lean/Uncode/Level1.lean): not
    cancelled, *fn* runs exactly once, never before the delay; cancelled in time, it never
    runs and the promise fails at once; a delay of zero is still later; a cancel after it
    ran changes nothing.

    The delay counts from this call, and *fn* runs whether or not the promise is awaited.
    A waiter that is itself cancelled only stops waiting; *fn* still runs.
    """
    promise = _Promise(fn, _clean_delay(delay_ms))
    return DeferredResult(promise=promise, cancel=promise.cancel)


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
