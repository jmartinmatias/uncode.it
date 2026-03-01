"""
Pipe function composition primitive.

Chains functions left-to-right so the output of each becomes the input of the next.
The backbone of data flow composition.
"""

from typing import TypeVar, Callable, Any, Union, Awaitable
import asyncio
from functools import reduce

T = TypeVar('T')
U = TypeVar('U')


def pipe(*functions: Callable[..., Any]) -> Callable[[Any], Any]:
    """
    Compose functions left-to-right.

    Chains functions so the output of each becomes the input of the next.
    Returns a new function that applies all functions in sequence.

    Args:
        *functions: Functions to compose (executed left-to-right)

    Returns:
        Composed function that applies all functions in sequence

    Example:
        >>> add_one = lambda x: x + 1
        >>> double = lambda x: x * 2
        >>> stringify = lambda x: str(x)
        >>> transform = pipe(add_one, double, stringify)
        >>> transform(5)
        '12'

    Note:
        - Empty pipe returns identity function
        - Single function pipe returns that function
        - Error in any function stops execution and propagates
    """
    if not functions:
        # Empty pipe returns identity function
        return lambda x: x
    
    if len(functions) == 1:
        # Single function pipe returns that function
        return functions[0]
    
    def piped(input_value: Any) -> Any:
        return reduce(lambda acc, func: func(acc), functions, input_value)
    
    return piped


def pipe_async(*functions: Union[Callable[..., Any], Callable[..., Awaitable[Any]]]) -> Callable[[Any], Awaitable[Any]]:
    """
    Async version of pipe for functions that return promises/coroutines.

    Awaits each function before passing result to the next.
    Handles both sync and async functions in the chain.

    Args:
        *functions: Sync or async functions to compose

    Returns:
        Async function that applies all functions in sequence, awaiting each

    Example:
        >>> async def add_one_async(x):
        ...     await asyncio.sleep(0.001)
        ...     return x + 1
        >>> def double(x):
        ...     return x * 2
        >>> async def stringify_async(x):
        ...     await asyncio.sleep(0.001)
        ...     return str(x)
        >>> transform = await pipe_async(add_one_async, double, stringify_async)
        >>> result = await transform(5)
        >>> print(result)
        '12'
    """
    if not functions:
        # Empty async pipe returns async identity function
        async def identity(x: Any) -> Any:
            return x
        return identity
    
    if len(functions) == 1:
        # Single function: wrap in async if needed
        func = functions[0]
        if asyncio.iscoroutinefunction(func):
            return func
        else:
            async def wrapped(x: Any) -> Any:
                return func(x)
            return wrapped
    
    async def piped_async(input_value: Any) -> Any:
        result = input_value
        
        for func in functions:
            if asyncio.iscoroutinefunction(func):
                result = await func(result)
            else:
                result = func(result)
        
        return result
    
    return piped_async


# Convenience function for common use case
def compose(*functions: Callable[..., Any]) -> Callable[[Any], Any]:
    """
    Right-to-left function composition (mathematical compose).

    This is the reverse of pipe - functions execute right-to-left.
    Provided for users familiar with mathematical composition.

    Args:
        *functions: Functions to compose (executed right-to-left)

    Returns:
        Composed function

    Example:
        >>> add_one = lambda x: x + 1
        >>> double = lambda x: x * 2
        >>> transform = compose(add_one, double)  # (double then add_one)
        >>> transform(5)
        11
    """
    return pipe(*reversed(functions))


__all__ = ['pipe', 'pipe_async', 'compose']