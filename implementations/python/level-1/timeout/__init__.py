"""timeout -- Bounded execution with a time limit.

Wraps sync or async operations.  If the operation does not complete
within the limit it raises ``UncodeTimeoutError``.

Exports:
    timeout(operation, ms, options=None)
    timeout_async(operation, ms, options=None)
    UncodeTimeoutError  (also aliased as TimeoutError)
    TimeoutOptions
    with_timeout(ms, message=None)   (decorator)
"""

from __future__ import annotations

import asyncio
import inspect
import threading
from dataclasses import dataclass
from functools import partial, wraps
from typing import Any, Awaitable, Callable, Optional, TypeVar, Union

__all__ = [
    "timeout",
    "timeout_async",
    "TimeoutError",
    "UncodeTimeoutError",
    "TimeoutOptions",
    "with_timeout",
    "timeout_with_cleanup",
    "race_with_timeout",
]

T = TypeVar("T")


class UncodeTimeoutError(Exception):
    """Raised when an operation exceeds its time limit."""

    def __init__(self, message: str = "Operation timed out") -> None:
        super().__init__(message)
        self.message = message


# Alias for backward compatibility -- tests import TimeoutError from here.
TimeoutError = UncodeTimeoutError


@dataclass(frozen=True, slots=True)
class TimeoutOptions:
    """Configuration for timeout behaviour.

    Attributes:
        on_timeout: Cleanup callback invoked on timeout.
        message: Custom error message.
    """

    on_timeout: Optional[Callable[[], None]] = None
    message: Optional[str] = None


# -- helpers -----------------------------------------------------------------

def _error_msg(ms: int, options: Optional[TimeoutOptions]) -> str:
    if options and options.message:
        return options.message
    return f"Operation timed out after {ms}ms"


def _fire_cleanup(options: Optional[TimeoutOptions]) -> None:
    if options and options.on_timeout:
        options.on_timeout()


def _on_thread(work: Callable[[], T]) -> "asyncio.Future[tuple[bool, Any]]":
    """Run *work* on a daemon thread of its own; a future of (True, its result) or (False, its error).

    Not the event loop's own pool: `asyncio.run` waits for that pool on the way out, so abandoned work
    held the caller past the limit, and the pool has few threads, so abandoned work filled it and new
    work timed out without having been started (until 25 Dec 2026).
    """
    loop = asyncio.get_running_loop()
    future = loop.create_future()

    def _settle(outcome: tuple) -> None:
        if not future.done():  # the limit passed and nobody waits: the late outcome is dropped
            future.set_result(outcome)

    def _work() -> None:
        try:
            outcome = (True, work())
        except BaseException as err:  # noqa: BLE001 - handed to the caller, unchanged
            outcome = (False, err)
        try:
            loop.call_soon_threadsafe(_settle, outcome)
        except RuntimeError:  # the loop is closed: nobody waits any more
            pass

    threading.Thread(target=_work, daemon=True).start()
    return future


async def _answer(operation: Union[Callable[[], T], Callable[[], Awaitable[T]]]) -> T:
    """The answer of a coroutine function, of a plain function, or of a plain function that gives back
    something to await, such as `lambda: fetch(url)`."""
    if asyncio.iscoroutinefunction(operation):
        return await operation()
    ok, value = await _on_thread(operation)
    if not ok:
        raise value
    return await value if inspect.isawaitable(value) else value


# -- sync timeout ------------------------------------------------------------

def timeout(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int,
    options: Optional[TimeoutOptions] = None,
) -> T:
    """Execute *operation* with a time limit (sync API).

    A plain function runs on a thread of its own and is left running when the limit passes. A coroutine
    function runs on an event loop on this thread and is cancelled then; one that blocks its loop
    (``time.sleep``) cannot be interrupted, and the call lasts as long as it does.

    Args:
        operation: Sync or async callable.
        ms: Timeout in milliseconds.
        options: Optional cleanup/message config.

    Returns:
        The result of *operation*.

    Raises:
        UncodeTimeoutError: If the operation exceeds *ms*.
    """
    if ms <= 0:
        _fire_cleanup(options)
        raise TimeoutError(
            options.message if options and options.message else "Immediate timeout (ms <= 0)"
        )

    if asyncio.iscoroutinefunction(operation):
        return asyncio.run(timeout_async(operation, ms, options))

    # The work runs on a daemon thread and this call waits for it no longer than the limit.
    # (A thread pool used as a context manager waits for the work on the way out, so the caller
    # got its TimeoutError only once the work had finished: the limit was not a limit.)
    # Whether the limit passed is read from the wait, never from the kind of error, so the
    # work's own TimeoutError (what sockets raise) comes out unchanged.
    box: list = []
    finished = threading.Event()

    def _work() -> None:
        try:
            value = operation()
            # `lambda: fetch(url)` gives back a coroutine: the work is not done before that is
            box.append((True, asyncio.run(value) if inspect.iscoroutine(value) else value))
        except BaseException as err:  # noqa: BLE001 - handed to the caller below, unchanged
            box.append((False, err))
        finally:
            finished.set()

    threading.Thread(target=_work, daemon=True).start()
    if not finished.wait(min(ms / 1000.0, threading.TIMEOUT_MAX)):  # above it (292 years) wait() raises
        _fire_cleanup(options)
        raise TimeoutError(_error_msg(ms, options))
    ok, value = box[0]
    if ok:
        return value
    raise value


# -- async timeout -----------------------------------------------------------

async def timeout_async(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int,
    options: Optional[TimeoutOptions] = None,
) -> T:
    """Execute *operation* with a time limit (async API).

    A plain function runs on a thread of its own and is left running when the limit passes. A coroutine
    is cancelled then; one that blocks the event loop (``time.sleep``) cannot be interrupted.

    Args:
        operation: Sync or async callable.
        ms: Timeout in milliseconds.
        options: Optional cleanup/message config.

    Returns:
        The result of *operation*.

    Raises:
        UncodeTimeoutError: If the operation exceeds *ms*.
    """
    if ms <= 0:
        _fire_cleanup(options)
        raise TimeoutError(
            options.message if options and options.message else "Immediate timeout (ms <= 0)"
        )

    # Whether the limit passed is read from the wait, never from the kind of error:
    # asyncio.TimeoutError is the builtin TimeoutError, which the work itself may raise.
    task = asyncio.ensure_future(_answer(operation))
    done, _ = await asyncio.wait({task}, timeout=ms / 1000.0)
    if not done:
        task.cancel()
        _fire_cleanup(options)
        raise TimeoutError(_error_msg(ms, options))
    return task.result()


# -- decorator ---------------------------------------------------------------

def with_timeout(
    ms: int,
    message: Optional[str] = None,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorator that adds a timeout to any function. A coroutine function stays one.

    Args:
        ms: Timeout in milliseconds.
        message: Custom error message on timeout.

    Returns:
        A decorator.
    """
    opts = TimeoutOptions(message=message) if message else None

    def _decorator(func: Callable[..., T]) -> Callable[..., T]:
        if asyncio.iscoroutinefunction(func):
            @wraps(func)
            async def _async_wrapper(*args: Any, **kwargs: Any) -> T:
                return await timeout_async(partial(func, *args, **kwargs), ms, opts)

            return _async_wrapper

        @wraps(func)
        def _wrapper(*args: Any, **kwargs: Any) -> T:
            return timeout(lambda: func(*args, **kwargs), ms, opts)

        return _wrapper

    return _decorator


# -- convenience wrappers ----------------------------------------------------

def timeout_with_cleanup(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int,
    cleanup: Callable[[], None],
    message: Optional[str] = None,
) -> T:
    """Execute *operation* with timeout and cleanup callback.

    Args:
        operation: Function to execute.
        ms: Timeout in milliseconds.
        cleanup: Called on timeout.
        message: Custom error message.

    Returns:
        The result of *operation*.
    """
    return timeout(operation, ms, TimeoutOptions(on_timeout=cleanup, message=message))


def race_with_timeout(
    *operations: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int = 5000,
) -> T:
    """Race multiple operations with a global timeout.

    Returns the result of whichever completes first within the timeout.

    Args:
        *operations: Functions to race.
        ms: Global timeout in milliseconds.

    Returns:
        The result of the first operation to complete.

    Raises:
        UncodeTimeoutError: If no operation completes in time.
    """

    if ms <= 0:
        raise TimeoutError("Immediate timeout (ms <= 0)")

    async def _race() -> T:
        # In the order they end. `asyncio.wait` gives back a set, and two works that end one right after
        # the other are both in it: which of them won was left to chance (until 25 Dec 2026).
        ended: list = []

        def _ended(task: asyncio.Task) -> None:
            ended.append(task)
            if not task.cancelled():
                task.exception()  # read, so that asyncio does not report a loser's error as never retrieved

        tasks = [asyncio.ensure_future(_answer(op)) for op in operations]
        for task in tasks:
            task.add_done_callback(_ended)
        # Whether the limit passed is read from the wait, never from the kind of error, as above.
        _, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED, timeout=ms / 1000.0)
        for task in pending:
            task.cancel()
        if ended:
            return ended[0].result()
        raise TimeoutError(f"All operations timed out after {ms}ms")

    return asyncio.run(_race())
