"""
If-then conditional execution primitive.

A composable conditional execution primitive that takes a predicate and two branches.
Returns the result of the executed branch based on predicate evaluation.
"""

from typing import TypeVar, Callable, Optional, Union, Awaitable
import asyncio
from functools import wraps

T = TypeVar('T')
U = TypeVar('U')


def if_then(
    predicate: Callable[[T], bool],
    then_branch: Callable[[T], U],
    else_branch: Optional[Callable[[T], U]] = None
) -> Callable[[T], Optional[U]]:
    """
    Create a conditional execution function.

    Args:
        predicate: Function that takes input and returns boolean
        then_branch: Function to execute when predicate is True
        else_branch: Optional function to execute when predicate is False

    Returns:
        Function that applies conditional logic to input

    Example:
        >>> is_positive = lambda x: x > 0
        >>> double = lambda x: x * 2
        >>> halve = lambda x: x / 2
        >>> conditional = if_then(is_positive, double, halve)
        >>> conditional(5)
        10
        >>> conditional(-4)
        -2.0
    """
    def conditional(input_value: T) -> Optional[U]:
        if predicate(input_value):
            return then_branch(input_value)
        elif else_branch is not None:
            return else_branch(input_value)
        else:
            return None
    
    return conditional


def if_then_async(
    predicate: Union[Callable[[T], bool], Callable[[T], Awaitable[bool]]],
    then_branch: Union[Callable[[T], U], Callable[[T], Awaitable[U]]],
    else_branch: Optional[Union[Callable[[T], U], Callable[[T], Awaitable[U]]]] = None
) -> Callable[[T], Awaitable[Optional[U]]]:
    """
    Async version of if_then for async predicates and branches.

    Args:
        predicate: Sync or async function that returns boolean
        then_branch: Sync or async function for true condition
        else_branch: Optional sync or async function for false condition

    Returns:
        Async function that applies conditional logic to input

    Example:
        >>> async def is_valid(x):
        ...     await asyncio.sleep(0.001)  # simulate async check
        ...     return x > 0
        >>> async def process(x):
        ...     await asyncio.sleep(0.001)  # simulate async work
        ...     return x * 2
        >>> conditional = await if_then_async(is_valid, process)
        >>> await conditional(5)
        10
    """
    async def conditional(input_value: T) -> Optional[U]:
        # Handle both sync and async predicates
        if asyncio.iscoroutinefunction(predicate):
            pred_result = await predicate(input_value)
        else:
            pred_result = predicate(input_value)
        
        if pred_result:
            if asyncio.iscoroutinefunction(then_branch):
                return await then_branch(input_value)
            else:
                return then_branch(input_value)
        elif else_branch is not None:
            if asyncio.iscoroutinefunction(else_branch):
                return await else_branch(input_value)
            else:
                return else_branch(input_value)
        else:
            return None
    
    return conditional


__all__ = ['if_then', 'if_then_async']