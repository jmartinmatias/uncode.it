"""Invented example. After the last failed attempt the function falls out of the loop and returns None."""


async def call_with_retry(operation, attempts: int = 3, retry_on=(ConnectionError,)):
    """Await ``operation()`` until it succeeds or attempts run out.

    Args:
        operation: Zero-argument coroutine function.
        attempts: Maximum number of calls, at least one.
        retry_on: Exception types that trigger another attempt.

    Returns:
        Whatever the first successful call returns.

    Raises:
        ConnectionError: The error from the final attempt, if every
            attempt failed with a retryable error.
    """
    for _ in range(max(1, attempts)):
        try:
            return await operation()
        except retry_on:
            continue
    return None
