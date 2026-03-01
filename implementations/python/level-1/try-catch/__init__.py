"""
TryCatch primitive.

Structured error capture and recovery. Wraps a function so that failures are
caught and transformed rather than propagated. Unlike retry (which repeats),
try-catch transforms the failure into a recoverable value or alternative path.
"""

from typing import TypeVar, Callable, Any, Union, Awaitable
import asyncio

A = TypeVar('A')
B = TypeVar('B')
C = TypeVar('C')


def try_catch(
    fn: Callable[[A], B],
    handler: Callable[[Exception, A], C],
) -> Callable[[A], Union[B, C]]:
    """
    Wrap fn with error recovery: if fn raises, call handler(error, input) instead.

    Args:
        fn: Function that may raise. Called with input.
        handler: Recovery function called with (error, original_input) on failure.
                 If handler raises, that error propagates.

    Returns:
        Function that returns fn(input) on success or handler(error, input) on failure.

    Example:
        >>> safe_parse = try_catch(
        ...     lambda s: int(s),
        ...     lambda err, s: 0,  # default to 0 on parse failure
        ... )
        >>> safe_parse("42")
        42
        >>> safe_parse("not a number")
        0
    """
    def guarded(input_value: A) -> Union[B, C]:
        try:
            return fn(input_value)
        except Exception as exc:
            return handler(exc, input_value)

    return guarded


def try_catch_async(
    fn: Union[Callable[[A], B], Callable[[A], Awaitable[B]]],
    handler: Union[
        Callable[[Exception, A], C],
        Callable[[Exception, A], Awaitable[C]]
    ],
) -> Callable[[A], Awaitable[Union[B, C]]]:
    """
    Async variant of try_catch — handles coroutine-returning functions.

    Args:
        fn: Sync or async function that may raise.
        handler: Sync or async recovery function called with (error, input) on failure.

    Returns:
        Async function that returns fn(input) on success or handler(error, input) on failure.

    Example:
        >>> async def fetch_user(user_id):
        ...     if user_id < 0:
        ...         raise ValueError("Invalid ID")
        ...     return {'id': user_id}
        >>>
        >>> safe_fetch = try_catch_async(
        ...     fetch_user,
        ...     lambda err, uid: {'id': uid, 'error': str(err)},
        ... )
        >>> await safe_fetch(42)
        {'id': 42}
        >>> await safe_fetch(-1)
        {'id': -1, 'error': 'Invalid ID'}
    """
    async def async_guarded(input_value: A) -> Union[B, C]:
        try:
            if asyncio.iscoroutinefunction(fn):
                return await fn(input_value)
            return fn(input_value)
        except Exception as exc:
            if asyncio.iscoroutinefunction(handler):
                return await handler(exc, input_value)
            return handler(exc, input_value)

    return async_guarded


__all__ = [
    'try_catch',
    'try_catch_async',
]
