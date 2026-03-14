"""
Defer primitive.

Schedule a function for later execution. The "do this next" primitive — defers work
to the next tick, a specific delay, or an idle period.
"""

from typing import TypeVar, Callable, Any, NamedTuple, Coroutine
import asyncio

A = TypeVar('A')


class DeferCancelledError(Exception):
    """Raised when a deferred execution is cancelled before it runs."""
    pass


class DeferredResult(NamedTuple):
    """
    Result of defer() containing the scheduled promise and a cancel function.

    Attributes:
        promise: Coroutine that resolves with fn's return value,
                 or raises DeferCancelledError if cancelled.
        cancel:  Callable that prevents fn from executing if not yet run.
    """
    promise: Coroutine
    cancel: Callable[[], None]


def defer(fn: Callable[[], A], delay_ms: float = 0) -> DeferredResult:
    """
    Schedule fn for execution after delay_ms milliseconds.

    Args:
        fn: Function to execute. Called with no arguments.
        delay_ms: Delay in milliseconds before execution. Default 0 (next tick).

    Returns:
        DeferredResult(promise, cancel) where:
            - promise: awaitable coroutine that returns fn's result
            - cancel: callable that cancels execution (rejects promise with DeferCancelledError)

    Example:
        >>> async def example():
        ...     result_holder = []
        ...     deferred = defer(lambda: 42, delay_ms=10)
        ...     result = await deferred.promise
        ...     print(result)  # 42
        ...
        >>> # Cancelling:
        >>> deferred = defer(lambda: 42, delay_ms=1000)
        >>> deferred.cancel()
        >>> try:
        ...     await deferred.promise  # raises DeferCancelledError
        ... except DeferCancelledError:
        ...     print("Cancelled!")
    """
    cancelled = False
    delay_s = delay_ms / 1000.0

    async def promise_coroutine() -> A:
        nonlocal cancelled
        await asyncio.sleep(delay_s)
        if cancelled:
            raise DeferCancelledError("Deferred execution was cancelled")
        return fn()

    def cancel() -> None:
        nonlocal cancelled
        cancelled = True

    return DeferredResult(promise=promise_coroutine(), cancel=cancel)


def defer_with_value(fn: Callable[[A], Any], value: A, delay_ms: float = 0) -> DeferredResult:
    """
    Convenience: defer fn called with a specific input value.

    Args:
        fn: Function to call with value.
        value: Argument to pass to fn.
        delay_ms: Delay in milliseconds.

    Returns:
        DeferredResult(promise, cancel).

    Example:
        >>> deferred = defer_with_value(lambda x: x * 2, 21, delay_ms=10)
        >>> result = await deferred.promise
        >>> result
        42
    """
    return defer(lambda: fn(value), delay_ms=delay_ms)


__all__ = [
    'defer',
    'defer_with_value',
    'DeferredResult',
    'DeferCancelledError',
]
