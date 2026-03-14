"""
Loop composable iteration primitives.

Functional wrappers for transform, filter, accumulate, and iterate-until patterns.
All functions return new collections without mutating inputs.
"""

from typing import TypeVar, Callable, List, Iterable, Any, Optional, Awaitable, Union
import asyncio
from functools import reduce

T = TypeVar('T')
U = TypeVar('U')
V = TypeVar('V')


def map_over(fn: Callable[[T, int], U]) -> Callable[[Iterable[T]], List[U]]:
    """
    Create a function that applies fn to each element of a collection.

    Args:
        fn: Function to apply to each element (receives item and index)

    Returns:
        Function that transforms collections using fn

    Example:
        >>> double = map_over(lambda x, i: x * 2)
        >>> double([1, 2, 3])
        [2, 4, 6]
        >>> with_index = map_over(lambda x, i: f"{i}: {x}")
        >>> with_index(['a', 'b', 'c'])
        ['0: a', '1: b', '2: c']
    """
    def mapper(items: Iterable[T]) -> List[U]:
        return [fn(item, index) for index, item in enumerate(items)]
    
    return mapper


def filter_by(predicate: Callable[[T, int], bool]) -> Callable[[Iterable[T]], List[T]]:
    """
    Create a function that filters elements based on predicate.

    Args:
        predicate: Function to test each element (receives item and index)

    Returns:
        Function that filters collections using predicate

    Example:
        >>> evens = filter_by(lambda x, i: x % 2 == 0)
        >>> evens([1, 2, 3, 4, 5])
        [2, 4]
        >>> first_three = filter_by(lambda x, i: i < 3)
        >>> first_three([10, 20, 30, 40, 50])
        [10, 20, 30]
    """
    def filterer(items: Iterable[T]) -> List[T]:
        return [item for index, item in enumerate(items) if predicate(item, index)]
    
    return filterer


def reduce_into(
    reducer: Callable[[U, T, int], U],
    initial: U
) -> Callable[[Iterable[T]], U]:
    """
    Create a function that reduces a collection to a single value.

    Args:
        reducer: Function to combine accumulator with each element
        initial: Initial value for the accumulator

    Returns:
        Function that reduces collections using reducer

    Example:
        >>> sum_all = reduce_into(lambda acc, x, i: acc + x, 0)
        >>> sum_all([1, 2, 3, 4])
        10
        >>> concat_with_index = reduce_into(lambda acc, x, i: acc + f"[{i}]{x}", "")
        >>> concat_with_index(['a', 'b', 'c'])
        '[0]a[1]b[2]c'
    """
    def reducer_func(items: Iterable[T]) -> U:
        accumulator = initial
        for index, item in enumerate(items):
            accumulator = reducer(accumulator, item, index)
        return accumulator
    
    return reducer_func


def iterate_until(
    step: Callable[[T], T],
    done: Callable[[T], bool],
    max_iter: int = 10000
) -> Callable[[T], T]:
    """
    Create a function that iterates until a condition is met.

    Repeatedly applies step function until done returns True or max_iter is reached.

    Args:
        step: Function to transform state on each iteration
        done: Function to test if iteration should stop
        max_iter: Maximum iterations to prevent infinite loops

    Returns:
        Function that iterates from initial state to final state

    Example:
        >>> countdown = iterate_until(
        ...     lambda x: x - 1,
        ...     lambda x: x <= 0
        ... )
        >>> countdown(5)
        0
        >>> fibonacci_until = iterate_until(
        ...     lambda state: (state[1], state[0] + state[1]),
        ...     lambda state: state[1] > 100
        ... )
        >>> fibonacci_until((0, 1))[1]  # Get the final fibonacci number
        144
    """
    def iterator(initial: T) -> T:
        current = initial
        iterations = 0
        
        while iterations < max_iter and not done(current):
            current = step(current)
            iterations += 1
        
        return current
    
    return iterator


# Async versions
def map_over_async(fn: Union[Callable[[T, int], U], Callable[[T, int], Awaitable[U]]]) -> Callable[[Iterable[T]], Awaitable[List[U]]]:
    """
    Async version of map_over for async transformation functions.

    Args:
        fn: Sync or async function to apply to each element

    Returns:
        Async function that transforms collections using fn

    Example:
        >>> async def async_double(x, i):
        ...     await asyncio.sleep(0.001)
        ...     return x * 2
        >>> mapper = map_over_async(async_double)
        >>> result = await mapper([1, 2, 3])
        >>> print(result)
        [2, 4, 6]
    """
    async def async_mapper(items: Iterable[T]) -> List[U]:
        results = []
        for index, item in enumerate(items):
            if asyncio.iscoroutinefunction(fn):
                result = await fn(item, index)
            else:
                result = fn(item, index)
            results.append(result)
        return results
    
    return async_mapper


def filter_by_async(predicate: Union[Callable[[T, int], bool], Callable[[T, int], Awaitable[bool]]]) -> Callable[[Iterable[T]], Awaitable[List[T]]]:
    """
    Async version of filter_by for async predicate functions.

    Args:
        predicate: Sync or async function to test each element

    Returns:
        Async function that filters collections using predicate

    Example:
        >>> async def is_valid_async(x, i):
        ...     await asyncio.sleep(0.001)
        ...     return x > 0
        >>> filterer = filter_by_async(is_valid_async)
        >>> result = await filterer([-1, 2, -3, 4])
        >>> print(result)
        [2, 4]
    """
    async def async_filterer(items: Iterable[T]) -> List[T]:
        results = []
        for index, item in enumerate(items):
            if asyncio.iscoroutinefunction(predicate):
                should_include = await predicate(item, index)
            else:
                should_include = predicate(item, index)
            
            if should_include:
                results.append(item)
        return results
    
    return async_filterer


def reduce_into_async(
    reducer: Union[Callable[[U, T, int], U], Callable[[U, T, int], Awaitable[U]]],
    initial: U
) -> Callable[[Iterable[T]], Awaitable[U]]:
    """
    Async version of reduce_into for async reducer functions.

    Args:
        reducer: Sync or async function to combine accumulator with each element
        initial: Initial value for the accumulator

    Returns:
        Async function that reduces collections using reducer

    Example:
        >>> async def async_sum(acc, x, i):
        ...     await asyncio.sleep(0.001)
        ...     return acc + x
        >>> summer = reduce_into_async(async_sum, 0)
        >>> result = await summer([1, 2, 3, 4])
        >>> print(result)
        10
    """
    async def async_reducer_func(items: Iterable[T]) -> U:
        accumulator = initial
        for index, item in enumerate(items):
            if asyncio.iscoroutinefunction(reducer):
                accumulator = await reducer(accumulator, item, index)
            else:
                accumulator = reducer(accumulator, item, index)
        return accumulator
    
    return async_reducer_func


# Convenience functions for common patterns
def map_with_filter(
    transform: Callable[[T, int], Optional[U]]
) -> Callable[[Iterable[T]], List[U]]:
    """
    Transform and filter in one pass. Return None from transform to filter out an element.

    Note: None is used as the filter sentinel, so legitimate None values cannot
    be preserved. Use separate map_over + filter_by if None is a valid output.

    Args:
        transform: Function that returns transformed value or None to filter out

    Returns:
        Function that transforms and filters collections

    Example:
        >>> transform_evens = map_with_filter(lambda x, i: x * 2 if x % 2 == 0 else None)
        >>> transform_evens([1, 2, 3, 4, 5])
        [4, 8]
    """
    def transformer_filter(items: Iterable[T]) -> List[U]:
        results = []
        for index, item in enumerate(items):
            result = transform(item, index)
            if result is not None:
                results.append(result)
        return results
    
    return transformer_filter


def take_while(predicate: Callable[[T, int], bool]) -> Callable[[Iterable[T]], List[T]]:
    """
    Take elements while predicate is true, stop at first false.

    Args:
        predicate: Function to test each element

    Returns:
        Function that takes elements while predicate is true

    Example:
        >>> take_small = take_while(lambda x, i: x < 5)
        >>> take_small([1, 2, 3, 6, 1, 2])  # Stops at 6
        [1, 2, 3]
    """
    def taker(items: Iterable[T]) -> List[T]:
        results = []
        for index, item in enumerate(items):
            if not predicate(item, index):
                break
            results.append(item)
        return results
    
    return taker


def drop_while(predicate: Callable[[T, int], bool]) -> Callable[[Iterable[T]], List[T]]:
    """
    Drop elements while predicate is true, keep the rest.

    Args:
        predicate: Function to test each element

    Returns:
        Function that drops elements while predicate is true

    Example:
        >>> drop_small = drop_while(lambda x, i: x < 5)
        >>> drop_small([1, 2, 3, 6, 1, 2])  # Starts keeping from 6
        [6, 1, 2]
    """
    def dropper(items: Iterable[T]) -> List[T]:
        results = []
        dropping = True
        for index, item in enumerate(items):
            if dropping and predicate(item, index):
                continue
            dropping = False
            results.append(item)
        return results
    
    return dropper


__all__ = [
    'map_over',
    'filter_by', 
    'reduce_into',
    'iterate_until',
    'map_over_async',
    'filter_by_async',
    'reduce_into_async',
    'map_with_filter',
    'take_while',
    'drop_while'
]