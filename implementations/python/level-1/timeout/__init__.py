"""
Timeout bounded execution primitive.

Wraps async operations with a time limit. If the operation doesn't complete
within the limit, it fails with an UncodeTimeoutError.
"""

import asyncio
import concurrent.futures
from typing import TypeVar, Callable, Optional, Any, Awaitable, Union
from dataclasses import dataclass
from functools import wraps

T = TypeVar('T')


class UncodeTimeoutError(Exception):
    """
    Timeout error raised when operations exceed time limit.

    Named UncodeTimeoutError to avoid shadowing Python's built-in TimeoutError.
    """
    def __init__(self, message: str = "Operation timed out"):
        super().__init__(message)
        self.message = message


# Alias for backward compatibility — tests import TimeoutError from this module
TimeoutError = UncodeTimeoutError


@dataclass
class TimeoutOptions:
    """Configuration options for timeout behavior."""
    on_timeout: Optional[Callable[[], None]] = None
    message: Optional[str] = None


def timeout(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int,
    options: Optional[TimeoutOptions] = None
) -> T:
    """
    Execute operation with a time limit (sync wrapper).

    Args:
        operation: Sync or async function to execute
        ms: Timeout in milliseconds
        options: Optional timeout configuration

    Returns:
        Result of operation execution

    Raises:
        TimeoutError: If operation doesn't complete within time limit

    Example:
        >>> def slow_operation():
        ...     import time
        ...     time.sleep(2)  # 2 seconds
        ...     return "completed"
        >>>
        >>> # This will timeout after 1 second
        >>> try:
        ...     result = timeout(slow_operation, 1000)
        ... except TimeoutError:
        ...     print("Operation timed out")
        'Operation timed out'
    """
    if ms <= 0:
        error_msg = options.message if options and options.message else "Immediate timeout (ms <= 0)"
        if options and options.on_timeout:
            options.on_timeout()
        raise TimeoutError(error_msg)

    if asyncio.iscoroutinefunction(operation):
        # For async operations, run in event loop
        return asyncio.run(timeout_async(operation, ms, options))
    else:
        # For sync operations, use thread pool with timeout
        return _timeout_sync(operation, ms, options)


async def timeout_async(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int,
    options: Optional[TimeoutOptions] = None
) -> T:
    """
    Execute async operation with a time limit.

    Args:
        operation: Sync or async function to execute
        ms: Timeout in milliseconds
        options: Optional timeout configuration

    Returns:
        Result of operation execution

    Raises:
        TimeoutError: If operation doesn't complete within time limit

    Example:
        >>> async def slow_async_operation():
        ...     await asyncio.sleep(2)  # 2 seconds
        ...     return "completed"
        >>>
        >>> # This will timeout after 1 second
        >>> try:
        ...     result = await timeout_async(slow_async_operation, 1000)
        ... except TimeoutError:
        ...     print("Operation timed out")
        'Operation timed out'
    """
    if ms <= 0:
        error_msg = options.message if options and options.message else "Immediate timeout (ms <= 0)"
        if options and options.on_timeout:
            options.on_timeout()
        raise TimeoutError(error_msg)

    timeout_seconds = ms / 1000.0

    try:
        if asyncio.iscoroutinefunction(operation):
            result = await asyncio.wait_for(operation(), timeout_seconds)
        else:
            # Run sync operation in thread pool
            loop = asyncio.get_event_loop()
            result = await asyncio.wait_for(
                loop.run_in_executor(None, operation),
                timeout_seconds
            )
        return result
    except asyncio.TimeoutError:
        # Call cleanup callback if provided
        if options and options.on_timeout:
            options.on_timeout()

        error_msg = options.message if options and options.message else f"Operation timed out after {ms}ms"
        raise TimeoutError(error_msg)


def _timeout_sync(
    operation: Callable[[], T],
    ms: int,
    options: Optional[TimeoutOptions]
) -> T:
    """
    Execute sync operation with timeout using thread pool.

    Args:
        operation: Sync function to execute
        ms: Timeout in milliseconds
        options: Optional timeout configuration

    Returns:
        Result of operation

    Raises:
        TimeoutError: If operation times out
    """
    timeout_seconds = ms / 1000.0

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        future = executor.submit(operation)

        try:
            result = future.result(timeout_seconds)
            return result
        except concurrent.futures.TimeoutError:
            # Attempt to cancel the future (may not always work)
            future.cancel()

            # Call cleanup callback if provided
            if options and options.on_timeout:
                options.on_timeout()

            error_msg = options.message if options and options.message else f"Operation timed out after {ms}ms"
            raise TimeoutError(error_msg)


# Convenience functions
def with_timeout(ms: int, message: str = None) -> Callable[[Callable], Callable]:
    """
    Decorator to add timeout to any function.

    Args:
        ms: Timeout in milliseconds
        message: Optional custom error message

    Returns:
        Decorator function

    Example:
        >>> @with_timeout(5000, "Database query took too long")
        ... def query_database():
        ...     # Some database operation
        ...     return "data"
        >>>
        >>> result = query_database()  # Will timeout after 5 seconds
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        def wrapper(*args, **kwargs):
            # Create a closure that calls the original function with args
            operation = lambda: func(*args, **kwargs)
            opts = TimeoutOptions(message=message) if message else None
            return timeout(operation, ms, opts)
        return wrapper
    return decorator


def timeout_with_cleanup(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    ms: int,
    cleanup: Callable[[], None],
    message: str = None
) -> T:
    """
    Execute operation with timeout and cleanup callback.

    Args:
        operation: Function to execute
        ms: Timeout in milliseconds
        cleanup: Function to call on timeout
        message: Optional custom error message

    Returns:
        Result of operation

    Example:
        >>> def cleanup_resources():
        ...     print("Cleaning up resources...")
        >>>
        >>> def long_operation():
        ...     # Some long-running operation
        ...     return "result"
        >>>
        >>> result = timeout_with_cleanup(
        ...     long_operation,
        ...     5000,
        ...     cleanup_resources,
        ...     "Operation took too long"
        ... )
    """
    options = TimeoutOptions(on_timeout=cleanup, message=message)
    return timeout(operation, ms, options)


def race_with_timeout(*operations: Union[Callable[[], T], Callable[[], Awaitable[T]]], ms: int = 5000) -> T:
    """
    Race multiple operations with a global timeout.

    Returns the result of whichever operation completes first, within the timeout.

    Args:
        *operations: Functions to race
        ms: Global timeout in milliseconds

    Returns:
        Result of first operation to complete

    Raises:
        TimeoutError: If all operations timeout

    Example:
        >>> def fast_operation():
        ...     return "fast"
        >>>
        >>> def slow_operation():
        ...     import time
        ...     time.sleep(2)
        ...     return "slow"
        >>>
        >>> result = race_with_timeout(fast_operation, slow_operation, ms=1000)
        >>> print(result)
        'fast'
    """
    async def race_async():
        loop = asyncio.get_event_loop()
        tasks = []
        for op in operations:
            if asyncio.iscoroutinefunction(op):
                tasks.append(asyncio.ensure_future(op()))
            else:
                # Run sync operation in thread pool
                tasks.append(asyncio.ensure_future(loop.run_in_executor(None, op)))

        try:
            done, pending = await asyncio.wait(
                tasks,
                return_when=asyncio.FIRST_COMPLETED,
                timeout=ms / 1000.0
            )

            # Cancel pending tasks
            for task in pending:
                task.cancel()

            if done:
                # Return result of first completed task
                return await next(iter(done))
            else:
                raise TimeoutError(f"All operations timed out after {ms}ms")

        except asyncio.TimeoutError:
            # Cancel all tasks
            for task in tasks:
                task.cancel()
            raise TimeoutError(f"All operations timed out after {ms}ms")

    return asyncio.run(race_async())


__all__ = [
    'timeout',
    'timeout_async',
    'TimeoutError',
    'UncodeTimeoutError',
    'TimeoutOptions',
    'with_timeout',
    'timeout_with_cleanup',
    'race_with_timeout'
]
