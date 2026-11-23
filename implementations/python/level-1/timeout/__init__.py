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
import threading
from dataclasses import dataclass
from functools import wraps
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


# -- sync timeout ------------------------------------------------------------

def timeout(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int,
    options: Optional[TimeoutOptions] = None,
) -> T:
    """Execute *operation* with a time limit (sync API).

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
            box.append((True, operation()))
        except BaseException as err:  # noqa: BLE001 - handed to the caller below, unchanged
            box.append((False, err))
        finally:
            finished.set()

    threading.Thread(target=_work, daemon=True).start()
    if not finished.wait(ms / 1000.0):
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
    if asyncio.iscoroutinefunction(operation):
        task = asyncio.ensure_future(operation())
    else:
        task = asyncio.ensure_future(asyncio.get_running_loop().run_in_executor(None, operation))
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
    """Decorator that adds a timeout to any function.

    Args:
        ms: Timeout in milliseconds.
        message: Custom error message on timeout.

    Returns:
        A decorator.
    """
    opts = TimeoutOptions(message=message) if message else None

    def _decorator(func: Callable[..., T]) -> Callable[..., T]:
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

    async def _race() -> T:
        loop = asyncio.get_event_loop()
        tasks = []
        for op in operations:
            if asyncio.iscoroutinefunction(op):
                tasks.append(asyncio.ensure_future(op()))
            else:
                tasks.append(asyncio.ensure_future(loop.run_in_executor(None, op)))

        try:
            done, pending = await asyncio.wait(
                tasks,
                return_when=asyncio.FIRST_COMPLETED,
                timeout=ms / 1000.0,
            )
            for task in pending:
                task.cancel()
            if done:
                return next(iter(done)).result()
            raise TimeoutError(f"All operations timed out after {ms}ms")
        except asyncio.TimeoutError:
            for task in tasks:
                task.cancel()
            raise TimeoutError(f"All operations timed out after {ms}ms")

    return asyncio.run(_race())
