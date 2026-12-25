"""retry -- Fault-tolerant execution with configurable backoff.

Wraps an operation and retries on failure.  Supports fixed, linear, and
exponential backoff strategies plus custom retry predicates.

Exports:
    retry(operation, options=None)
    retry_async(operation, options=None)
    RetryOptions
    BackoffStrategy
"""

import asyncio
import inspect
import time
from dataclasses import dataclass
from enum import Enum
from typing import Awaitable, Callable, Optional, TypeVar, Union

__all__ = [
    "retry",
    "retry_async",
    "RetryOptions",
    "BackoffStrategy",
    "retry_with_exponential_backoff",
    "retry_with_fixed_delay",
    "retry_on_specific_errors",
    "retry_with_logging",
]

T = TypeVar("T")


class BackoffStrategy(Enum):
    """Backoff strategy for retry delays."""

    FIXED = "fixed"
    EXPONENTIAL = "exponential"
    LINEAR = "linear"


@dataclass
class RetryOptions:
    """Configuration for retry behaviour.

    Attributes:
        max_attempts: Total attempts (including first try).
        delay_ms: Base delay in milliseconds.
        backoff: Delay scaling strategy, or its name: "fixed", "exponential", "linear".
        should_retry: Predicate ``(error, attempt) -> bool``.
        on_retry: Callback ``(error, attempt) -> None`` fired before each retry.
    """

    max_attempts: int = 3
    delay_ms: int = 1000
    backoff: Union[BackoffStrategy, str] = BackoffStrategy.EXPONENTIAL
    should_retry: Optional[Callable[[Exception, int], bool]] = None
    on_retry: Optional[Callable[[Exception, int], None]] = None


# -- the limit ---------------------------------------------------------------

def _limit(max_attempts: int) -> int:
    """At least one attempt is always made. NaN, infinity, None or anything else that int() refuses
    counts as the default, 3, as in TypeScript. Before, int() raised and the operation never ran."""
    try:
        return max(1, int(max_attempts))
    except (TypeError, ValueError, OverflowError):
        return RetryOptions.max_attempts


# -- delay calculation -------------------------------------------------------

# The longest wait this brick asks for, about 100 years. A wait beyond what the clock can hold
# (infinity too) makes time.sleep raise, and that error hid the real one. The limit is a little
# above 292 years, less the time the machine has been up, so threading.TIMEOUT_MAX is too long.
_LONGEST_WAIT_S = 100 * 365 * 86400.0


def _delay_seconds(base_ms: int, strategy: Union[BackoffStrategy, str], attempt: int) -> float:
    """Compute the delay in seconds for a given attempt (1-indexed)."""
    if not base_ms > 0:
        return 0.0  # a negative delay means no delay; time.sleep(-x) would raise and hide the real error
    try:
        if strategy in (BackoffStrategy.FIXED, "fixed"):  # by name too, as the spec writes it
            ms = base_ms
        elif strategy in (BackoffStrategy.LINEAR, "linear"):
            ms = base_ms * attempt
        else:  # EXPONENTIAL
            ms = base_ms * (2 ** (attempt - 1))
        seconds = ms / 1000.0
    except OverflowError:
        seconds = _LONGEST_WAIT_S
    return min(seconds, _LONGEST_WAIT_S)


# -- sync retry --------------------------------------------------------------

def retry(
    operation: Callable[[], T],
    options: Optional[RetryOptions] = None,
) -> T:
    """Execute *operation* with retry logic on failure.

    Args:
        operation: Zero-argument callable.
        options: Retry configuration (defaults to 3 attempts, exponential).

    Returns:
        The result of the first successful invocation.

    Raises:
        Exception: The **last** exception if all attempts are exhausted.
    """
    opts = options or RetryOptions()
    last_error: Optional[Exception] = None

    max_attempts = _limit(opts.max_attempts)
    for attempt in range(1, max_attempts + 1):
        try:
            return operation()
        except Exception as exc:
            last_error = exc
            if opts.should_retry is not None and not opts.should_retry(exc, attempt):
                raise
            if attempt == max_attempts:
                break
            if opts.on_retry is not None:
                opts.on_retry(exc, attempt)
            time.sleep(_delay_seconds(opts.delay_ms, opts.backoff, attempt))

    raise last_error  # type: ignore[misc]


# -- async retry -------------------------------------------------------------

async def retry_async(
    operation: Union[Callable[[], T], Callable[[], Awaitable[T]]],
    options: Optional[RetryOptions] = None,
) -> T:
    """Async variant of ``retry``.

    Args:
        operation: Sync or async zero-argument callable.
        options: Retry configuration.

    Returns:
        The result of the first successful invocation.

    Raises:
        Exception: The **last** exception if all attempts are exhausted.
    """
    opts = options or RetryOptions()
    last_error: Optional[Exception] = None

    max_attempts = _limit(opts.max_attempts)
    for attempt in range(1, max_attempts + 1):
        try:
            # Await whatever comes back if it can be awaited: a plain function that returns a coroutine
            # (lambda: fetch()) used to be handed back un-run, as if it had succeeded.
            result = operation()
            if inspect.isawaitable(result):
                result = await result
            return result
        except Exception as exc:
            last_error = exc
            if opts.should_retry is not None and not opts.should_retry(exc, attempt):
                raise
            if attempt == max_attempts:
                break
            if opts.on_retry is not None:
                opts.on_retry(exc, attempt)
            await asyncio.sleep(_delay_seconds(opts.delay_ms, opts.backoff, attempt))

    raise last_error  # type: ignore[misc]


# -- convenience wrappers ----------------------------------------------------

def retry_with_exponential_backoff(
    operation: Callable[[], T],
    max_attempts: int = 3,
    initial_delay_ms: int = 1000,
) -> T:
    """Retry with exponential backoff."""
    return retry(
        operation,
        RetryOptions(max_attempts=max_attempts, delay_ms=initial_delay_ms, backoff=BackoffStrategy.EXPONENTIAL),
    )


def retry_with_fixed_delay(
    operation: Callable[[], T],
    max_attempts: int = 3,
    delay_ms: int = 1000,
) -> T:
    """Retry with fixed delay between attempts."""
    return retry(
        operation,
        RetryOptions(max_attempts=max_attempts, delay_ms=delay_ms, backoff=BackoffStrategy.FIXED),
    )


def retry_on_specific_errors(
    operation: Callable[[], T],
    error_types: tuple,
    max_attempts: int = 3,
    delay_ms: int = 1000,
) -> T:
    """Retry only on specific exception types."""
    return retry(
        operation,
        RetryOptions(
            max_attempts=max_attempts,
            delay_ms=delay_ms,
            should_retry=lambda err, _attempt: isinstance(err, error_types),
        ),
    )


def retry_with_logging(
    operation: Callable[[], T],
    max_attempts: int = 3,
    delay_ms: int = 1000,
    logger: Optional[Callable[[str], None]] = None,
) -> T:
    """Retry with logging of each retry attempt."""
    log = logger or print
    return retry(
        operation,
        RetryOptions(
            max_attempts=max_attempts,
            delay_ms=delay_ms,
            on_retry=lambda err, attempt: log(
                f"Retry attempt {attempt} failed with {type(err).__name__}: {err}"
            ),
        ),
    )
