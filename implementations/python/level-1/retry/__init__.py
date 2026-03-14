"""
Retry fault-tolerant execution primitive.

Wraps operations and retries on failure with configurable strategy.
Supports different backoff strategies and custom retry conditions.
"""

import time
import asyncio
from typing import TypeVar, Callable, Optional, Any, Union, Awaitable
from enum import Enum
from dataclasses import dataclass

T = TypeVar('T')


class BackoffStrategy(Enum):
    """Backoff strategy for retry delays."""
    FIXED = "fixed"
    EXPONENTIAL = "exponential"  
    LINEAR = "linear"


@dataclass
class RetryOptions:
    """Configuration options for retry behavior."""
    max_attempts: int = 3
    delay_ms: int = 1000
    backoff: BackoffStrategy = BackoffStrategy.EXPONENTIAL
    should_retry: Optional[Callable[[Exception, int], bool]] = None
    on_retry: Optional[Callable[[Exception, int], None]] = None


def retry(
    operation: Callable[[], T],
    options: Optional[RetryOptions] = None
) -> T:
    """
    Execute operation with retry logic on failure.

    Args:
        operation: Function to execute (takes no arguments)
        options: Retry configuration options

    Returns:
        Result of successful operation execution

    Raises:
        Exception: The last exception if all retry attempts are exhausted

    Example:
        >>> def flaky_operation():
        ...     import random
        ...     if random.random() < 0.7:  # 70% chance of failure
        ...         raise ValueError("Random failure")
        ...     return "Success!"
        >>> 
        >>> options = RetryOptions(max_attempts=5, delay_ms=100)
        >>> result = retry(flaky_operation, options)
        >>> print(result)
        'Success!'
    """
    if options is None:
        options = RetryOptions()
    
    last_exception = None
    
    for attempt in range(1, options.max_attempts + 1):
        try:
            return operation()
        except Exception as e:
            last_exception = e
            
            # Check if we should retry this exception
            if options.should_retry is not None and not options.should_retry(e, attempt):
                raise e
            
            # If this was the last attempt, don't wait or call retry callback
            if attempt == options.max_attempts:
                break
            
            # Call retry callback if provided
            if options.on_retry is not None:
                options.on_retry(e, attempt)
            
            # Calculate delay and wait.
            # Note: uses blocking time.sleep(); for async contexts use retry_async.
            delay_seconds = _calculate_delay(options.delay_ms, options.backoff, attempt) / 1000.0
            time.sleep(delay_seconds)
    
    # All attempts exhausted, raise the last exception
    if last_exception is not None:
        raise last_exception
    else:
        # This shouldn't happen, but just in case
        raise RuntimeError("Retry failed with no exception recorded")


async def retry_async(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    options: Optional[RetryOptions] = None
) -> T:
    """
    Async version of retry for async operations.

    Args:
        operation: Sync or async function to execute
        options: Retry configuration options

    Returns:
        Result of successful operation execution

    Raises:
        Exception: The last exception if all retry attempts are exhausted

    Example:
        >>> async def flaky_async_operation():
        ...     import random
        ...     if random.random() < 0.7:
        ...         raise ValueError("Async failure")
        ...     return "Async Success!"
        >>> 
        >>> options = RetryOptions(max_attempts=3, delay_ms=50)
        >>> result = await retry_async(flaky_async_operation, options)
        >>> print(result)
        'Async Success!'
    """
    if options is None:
        options = RetryOptions()
    
    last_exception = None
    
    for attempt in range(1, options.max_attempts + 1):
        try:
            if asyncio.iscoroutinefunction(operation):
                return await operation()
            else:
                return operation()
        except Exception as e:
            last_exception = e
            
            # Check if we should retry this exception
            if options.should_retry is not None and not options.should_retry(e, attempt):
                raise e
            
            # If this was the last attempt, don't wait or call retry callback
            if attempt == options.max_attempts:
                break
            
            # Call retry callback if provided
            if options.on_retry is not None:
                options.on_retry(e, attempt)
            
            # Calculate delay and wait (async)
            delay_seconds = _calculate_delay(options.delay_ms, options.backoff, attempt) / 1000.0
            await asyncio.sleep(delay_seconds)
    
    # All attempts exhausted, raise the last exception
    if last_exception is not None:
        raise last_exception
    else:
        raise RuntimeError("Async retry failed with no exception recorded")


def _calculate_delay(base_delay_ms: int, strategy: BackoffStrategy, attempt: int) -> int:
    """
    Calculate delay in milliseconds based on backoff strategy.
    
    Args:
        base_delay_ms: Base delay in milliseconds
        strategy: Backoff strategy to use
        attempt: Current attempt number (1-indexed)
    
    Returns:
        Delay in milliseconds for this attempt
    """
    if strategy == BackoffStrategy.FIXED:
        return base_delay_ms
    elif strategy == BackoffStrategy.LINEAR:
        return base_delay_ms * attempt
    elif strategy == BackoffStrategy.EXPONENTIAL:
        return base_delay_ms * (2 ** (attempt - 1))
    else:
        return base_delay_ms


# Convenience functions for common retry patterns
def retry_with_exponential_backoff(
    operation: Callable[[], T],
    max_attempts: int = 3,
    initial_delay_ms: int = 1000
) -> T:
    """
    Retry with exponential backoff (doubling delay each time).
    
    Args:
        operation: Function to retry
        max_attempts: Maximum number of attempts
        initial_delay_ms: Initial delay in milliseconds
    
    Returns:
        Result of successful operation
    """
    options = RetryOptions(
        max_attempts=max_attempts,
        delay_ms=initial_delay_ms,
        backoff=BackoffStrategy.EXPONENTIAL
    )
    return retry(operation, options)


def retry_with_fixed_delay(
    operation: Callable[[], T],
    max_attempts: int = 3,
    delay_ms: int = 1000
) -> T:
    """
    Retry with fixed delay between attempts.
    
    Args:
        operation: Function to retry
        max_attempts: Maximum number of attempts
        delay_ms: Fixed delay in milliseconds
    
    Returns:
        Result of successful operation
    """
    options = RetryOptions(
        max_attempts=max_attempts,
        delay_ms=delay_ms,
        backoff=BackoffStrategy.FIXED
    )
    return retry(operation, options)


def retry_on_specific_errors(
    operation: Callable[[], T],
    error_types: tuple,
    max_attempts: int = 3,
    delay_ms: int = 1000
) -> T:
    """
    Retry only on specific types of errors.
    
    Args:
        operation: Function to retry
        error_types: Tuple of exception types to retry on
        max_attempts: Maximum number of attempts
        delay_ms: Delay in milliseconds
    
    Returns:
        Result of successful operation
    """
    def should_retry_error(error: Exception, attempt: int) -> bool:
        return isinstance(error, error_types)
    
    options = RetryOptions(
        max_attempts=max_attempts,
        delay_ms=delay_ms,
        should_retry=should_retry_error
    )
    return retry(operation, options)


def retry_with_logging(
    operation: Callable[[], T],
    max_attempts: int = 3,
    delay_ms: int = 1000,
    logger: Optional[Callable[[str], None]] = None
) -> T:
    """
    Retry with logging of retry attempts.
    
    Args:
        operation: Function to retry
        max_attempts: Maximum number of attempts
        delay_ms: Delay in milliseconds
        logger: Optional logging function (defaults to print)
    
    Returns:
        Result of successful operation
    """
    if logger is None:
        logger = print
    
    def on_retry_callback(error: Exception, attempt: int):
        logger(f"Retry attempt {attempt} failed with {type(error).__name__}: {error}")
    
    options = RetryOptions(
        max_attempts=max_attempts,
        delay_ms=delay_ms,
        on_retry=on_retry_callback
    )
    return retry(operation, options)


__all__ = [
    'retry',
    'retry_async', 
    'RetryOptions',
    'BackoffStrategy',
    'retry_with_exponential_backoff',
    'retry_with_fixed_delay',
    'retry_on_specific_errors',
    'retry_with_logging'
]