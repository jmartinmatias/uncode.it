"""timeout -- Bounded execution with a time limit.

Wraps sync or async operations.  If the operation does not complete
within the limit it raises ``UncodeTimeoutError``, and the operation is told to stop:
async work is cancelled, and a plain function can ask ``cancelled()``. Python cannot
stop a plain function that never asks: it runs to its end and its result is dropped.

Exports:
    timeout(operation, ms, options=None)
    timeout_async(operation, ms, options=None)
    cancelled()  (asked by the operation: has its limit passed?)
    UncodeTimeoutError  (also aliased as TimeoutError)
    TimeoutOptions
    with_timeout(ms, message=None)   (decorator)
"""

from __future__ import annotations

import asyncio
import inspect
import threading
from contextlib import contextmanager
from contextvars import ContextVar, copy_context
from dataclasses import dataclass
from functools import partial, wraps
from typing import Any, Awaitable, Callable, Iterator, Optional, Sequence, Tuple, TypeVar, Union

__all__ = [
    "timeout",
    "timeout_async",
    "cancelled",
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


# -- telling the work to stop --------------------------------------------------

class _Stop:
    """Whether one piece of work has been told to stop, and what else is to be told with it."""

    def __init__(self) -> None:
        self.told = False
        self._also: list = []
        self._lock = threading.Lock()

    def tell(self) -> None:
        with self._lock:
            self.told, also, self._also = True, self._also, []
        for tell in also:
            tell()

    @contextmanager
    def telling(self, tell: Callable[[], None]) -> Iterator[None]:
        """Call *tell* when this is told while the body runs; at once when it was told before."""
        with self._lock:
            before = self.told
            if not before:
                self._also.append(tell)
        if before:
            tell()
        try:
            yield
        finally:
            with self._lock:
                if tell in self._also:
                    self._also.remove(tell)


# The work that is running here, when a limit is on it.
_STOP: ContextVar[Optional[_Stop]] = ContextVar("uncode_timeout_stop", default=None)


def cancelled() -> bool:
    """Has the limit on the work that is running here passed, or that of a limit around it?

    For a plain function under a limit: nothing in Python can stop it from outside, so one that
    takes long asks now and then, and ends. Always False outside a limit.
    """
    stop = _STOP.get()
    return stop is not None and stop.told


@contextmanager
def _with_the_caller(tell: Callable[[], None]) -> Iterator[None]:
    """While the body runs: *tell* when the work that made this call is itself told to stop."""
    outer = _STOP.get()
    if outer is None:
        yield
    else:
        with outer.telling(tell):
            yield


def _canceller(*tasks: Any) -> Callable[[], None]:
    """Cancels *tasks* of the running loop, from any thread."""
    loop = asyncio.get_running_loop()

    def _cancel() -> None:
        for task in tasks:
            task.cancel()

    def _tell() -> None:
        try:
            loop.call_soon_threadsafe(_cancel)
        except RuntimeError:
            pass  # the loop is closed: the tasks are over

    return _tell


# -- helpers -----------------------------------------------------------------

def _error_msg(ms: int, options: Optional[TimeoutOptions]) -> str:
    if options and options.message:
        return options.message
    return f"Operation timed out after {ms}ms"


def _fire_cleanup(options: Optional[TimeoutOptions]) -> None:
    if options and options.on_timeout:
        options.on_timeout()


async def _wait_for(work: Awaitable[Any], stop: _Stop) -> Any:
    """Await *work*, which is cancelled when *stop* is told."""
    with stop.telling(_canceller(asyncio.current_task())):
        return await work


async def _on_own_thread(operation: Callable[[], Any], stop: _Stop) -> Tuple[bool, Any]:
    """Run a plain function on a daemon thread of its own; gives how it ended.

    Not on the event loop's shared pool: work that never ends keeps its place there, so after a
    few of them a quick call only stood in line until its limit had passed, and the program
    could not end before they did.
    """
    loop = asyncio.get_running_loop()
    future: asyncio.Future[Tuple[bool, Any]] = loop.create_future()

    def _deliver(outcome: Tuple[bool, Any]) -> None:
        if not future.done():  # else the limit came first
            future.set_result(outcome)

    def _work() -> None:
        _STOP.set(stop)
        try:
            outcome = (True, operation())
        except BaseException as err:  # noqa: BLE001 - handed to the caller, unchanged
            outcome = (False, err)
        try:
            loop.call_soon_threadsafe(_deliver, outcome)
        except RuntimeError:
            pass  # the loop is closed: nobody is waiting any more

    threading.Thread(target=_work, daemon=True).start()
    return await future


async def _to_the_end(operation: Callable[[], Any]) -> Tuple[bool, Any]:
    """Run *operation* to its end: whatever it hands back is waited for when it can be.

    Asking only "is it a coroutine function?" misses a plain function that hands back a coroutine
    (``lambda: fetch(x)``): its coroutine came out un-run, as the result, with no limit on it.

    A plain function's own error is handed over, not raised: a SystemExit raised here, inside a
    task, would end the event loop before the caller could catch it.

    This runs as a task of its own, which is cancelled when the limit passes. The coroutine sees
    that itself; a plain function, also one that the coroutine gave to a thread, asks cancelled().
    """
    stop = _Stop()
    _STOP.set(stop)  # in this task alone
    try:
        if inspect.iscoroutinefunction(operation):
            return True, await operation()
        ok, value = await _on_own_thread(operation, stop)
        if ok and inspect.isawaitable(value):
            value = await value
        return ok, value
    except asyncio.CancelledError:
        stop.tell()
        raise


def _open(outcome: Tuple[bool, Any]) -> Any:
    ok, value = outcome
    if ok:
        return value
    raise value


# -- sync timeout ------------------------------------------------------------

def _first_to_end(operations: Sequence[Callable[[], Any]], ms: float) -> Optional[Tuple[bool, Any]]:
    """Run the operations beside this thread, wait for the first to end, no longer than the limit, and
    tell the others to stop. Gives how the first ended, or None when the limit passed before.

    Each runs on a daemon thread of its own, but the coroutine functions of a race share one, with an
    event loop: they may wait for each other. None runs on the caller's thread. (A thread pool used as a
    context manager waits for the work on the way out, and until 25 Dec 2026 coroutine functions ran on
    an event loop here, where one that blocks its loop blocked the caller too: the limit was no limit.)
    """
    ended: list = []  # in the order they end
    one_ended = threading.Event()
    stops = [_Stop() for _ in operations]

    def _end(stop: _Stop, ok: bool, value: Any) -> None:
        ended.append((stop, ok, value))
        one_ended.set()

    def _alone(operation: Callable[[], Any], stop: _Stop) -> None:
        _STOP.set(stop)
        try:
            value = operation()
            if inspect.isawaitable(value):  # also what a plain function hands back; over when its loop is closed
                value = asyncio.run(_wait_for(value, stop))
        except BaseException as err:  # noqa: BLE001 - handed to the caller, unchanged
            _end(stop, False, err)
        else:
            _end(stop, True, value)

    async def _on_the_shared_loop(operation: Callable[[], Awaitable[Any]], stop: _Stop) -> None:
        _STOP.set(stop)  # in this task alone
        try:
            value = await _wait_for(operation(), stop)
        except BaseException as err:  # noqa: BLE001 - as above; a SystemExit would end the loop for all
            _end(stop, False, err)
        else:
            _end(stop, True, value)

    async def _together() -> None:
        await asyncio.gather(*(_on_the_shared_loop(operation, stop) for operation, stop in sharing))

    works: list = []
    sharing: list = []
    here = copy_context().run  # coroutine functions see the caller's context variables, as on the caller's thread
    for operation, stop in zip(operations, stops):
        if not inspect.iscoroutinefunction(operation):
            works.append(partial(_alone, operation, stop))
        elif len(operations) == 1:
            works.append(partial(here, _alone, operation, stop))
        else:
            sharing.append((operation, stop))
    if sharing:
        works.append(partial(here, lambda: asyncio.run(_together())))

    def _tell_all(but: Optional[_Stop] = None) -> None:
        for stop in stops:
            if stop is not but:
                stop.tell()

    with _with_the_caller(_tell_all):
        try:
            for work in works:
                threading.Thread(target=work, daemon=True).start()
            # Beyond what a wait can hold (infinity too) wait() raises; such a limit is as good as none.
            in_time = one_ended.wait(min(ms / 1000.0, threading.TIMEOUT_MAX))
        except BaseException:  # Ctrl-C: nobody waits for the work any more
            _tell_all()
            raise
    # Whether the limit passed is read from the wait, never from the kind of error, so the
    # work's own TimeoutError (what sockets raise) comes out unchanged.
    if not in_time:
        _tell_all()
        return None
    winner, ok, value = ended[0]
    _tell_all(but=winner)
    return ok, value


def _not_from_a_running_loop(name: str) -> None:
    """A wait here would stop the event loop that runs the caller, and the work would run on another."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return
    raise RuntimeError(f"{name}() would stop the event loop that is running here: await timeout_async() instead")


def timeout(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int,
    options: Optional[TimeoutOptions] = None,
) -> T:
    """Execute *operation* with a time limit (sync API).

    The operation runs on a daemon thread of its own, async work on an event loop there, so the limit
    holds whatever it does, blocking that loop included. When the limit passes it is told to stop: a
    coroutine is cancelled, and a plain function can ask ``cancelled()``.

    A coroutine that must run on the caller's own thread, or whose cleaning up must be over before
    this returns, takes ``asyncio.run(timeout_async(operation, ms))``. There, one that blocks its loop
    is not limited.

    Args:
        operation: Sync or async callable.
        ms: Timeout in milliseconds.
        options: Optional cleanup/message config.

    Returns:
        The result of *operation*.

    Raises:
        UncodeTimeoutError: If the operation exceeds *ms*.
    """
    if not ms > 0:  # also a limit that is not a number
        _fire_cleanup(options)
        raise TimeoutError(
            options.message if options and options.message else "Immediate timeout (ms <= 0)"
        )
    if inspect.iscoroutinefunction(operation):
        _not_from_a_running_loop("timeout")
    outcome = _first_to_end([operation], ms)
    if outcome is None:
        _fire_cleanup(options)
        raise TimeoutError(_error_msg(ms, options))
    return _open(outcome)


# -- async timeout -----------------------------------------------------------

async def timeout_async(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int,
    options: Optional[TimeoutOptions] = None,
) -> T:
    """Execute *operation* with a time limit (async API).

    When the limit passes, or this call is cancelled, the operation is told to stop. A plain function
    runs on a thread of its own and can ask ``cancelled()``. A coroutine is cancelled. One that blocks
    the event loop (``time.sleep``) holds up this call too, which waits on the same loop: no limit can
    pass there. Hand the blocking part over as a plain function, or use ``timeout``.

    Args:
        operation: Sync or async callable.
        ms: Timeout in milliseconds.
        options: Optional cleanup/message config.

    Returns:
        The result of *operation*.

    Raises:
        UncodeTimeoutError: If the operation exceeds *ms*.
    """
    if not ms > 0:  # also a limit that is not a number
        _fire_cleanup(options)
        raise TimeoutError(
            options.message if options and options.message else "Immediate timeout (ms <= 0)"
        )

    # Whether the limit passed is read from the wait, never from the kind of error:
    # asyncio.TimeoutError is the builtin TimeoutError, which the work itself may raise.
    task = asyncio.ensure_future(_to_the_end(operation))
    with _with_the_caller(_canceller(task)):
        try:
            done, _ = await asyncio.wait({task}, timeout=ms / 1000.0)
        except asyncio.CancelledError:  # this call was cancelled; asyncio.wait leaves the work running
            task.cancel()
            raise
    if not done:
        task.cancel()
        _fire_cleanup(options)
        raise TimeoutError(_error_msg(ms, options))
    return _open(task.result())


# -- decorator ---------------------------------------------------------------

def with_timeout(
    ms: int,
    message: Optional[str] = None,
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """Decorator that adds a timeout to any function. An async function stays async, and so does
    a plain one that hands back async work to a caller in an event loop.

    Args:
        ms: Timeout in milliseconds.
        message: Custom error message on timeout.

    Returns:
        A decorator.
    """
    opts = TimeoutOptions(message=message) if message else None

    def _decorator(func: Callable[..., T]) -> Callable[..., T]:
        if inspect.iscoroutinefunction(func):
            @wraps(func)
            async def _async_wrapper(*args: Any, **kwargs: Any) -> Any:
                async def _call() -> Any:
                    return await func(*args, **kwargs)

                return await timeout_async(_call, ms, opts)

            return _async_wrapper  # type: ignore[return-value]

        @wraps(func)
        def _wrapper(*args: Any, **kwargs: Any) -> T:
            try:
                asyncio.get_running_loop()
            except RuntimeError:
                return timeout(lambda: func(*args, **kwargs), ms, opts)
            # Called from async code. Async work that a plain function hands back (another
            # decorator may have wrapped the async one) belongs to the caller's own loop and is
            # awaited there, like that of an async function: hand it back with the limit on it.
            (value,) = timeout(lambda: (func(*args, **kwargs),), ms, opts)
            return timeout_async(lambda: value, ms, opts) if inspect.isawaitable(value) else value  # type: ignore[return-value]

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

    Returns the result of whichever completes first within the timeout. The others are told to stop,
    and all of them when the timeout passes. A plain function runs on a thread of its own; the coroutine
    functions share an event loop, on another, so one that blocks it holds up the other coroutines, but
    neither the plain functions nor the limit.

    Args:
        *operations: Functions to race.
        ms: Global timeout in milliseconds.

    Returns:
        The result of the first operation to complete.

    Raises:
        UncodeTimeoutError: If no operation completes in time.
    """

    if not ms > 0:  # also a limit that is not a number
        raise TimeoutError("Immediate timeout (ms <= 0)")
    if not operations:
        raise ValueError("race_with_timeout() needs an operation")
    _not_from_a_running_loop("race_with_timeout")
    outcome = _first_to_end(operations, ms)
    if outcome is None:
        raise TimeoutError(f"All operations timed out after {ms}ms")
    return _open(outcome)
