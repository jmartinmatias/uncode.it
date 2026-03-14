"""
Pipe function composition primitive.

Chains functions left-to-right so the output of each becomes the input of the next.
The backbone of data flow composition.
"""

from typing import TypeVar, Callable, Any, Union, Awaitable
import asyncio
import sys
import os
import importlib.util

T = TypeVar('T')
U = TypeVar('U')

# Import compose_all from L0 compose to avoid reimplementing
def _load_l0_compose():
    _root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
    _compose_path = os.path.join(_root, 'implementations', 'python', 'level-0', 'compose', '__init__.py')
    mod_name = 'compose_l0'
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, _compose_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod

_compose_mod = _load_l0_compose()
_compose_all = _compose_mod.compose_all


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
        return lambda x: x

    if len(functions) == 1:
        return functions[0]

    return _compose_all(*functions)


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
        async def identity(x: Any) -> Any:
            return x
        return identity

    if len(functions) == 1:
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
