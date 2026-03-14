"""
Reduce collection primitive.

Accumulate a collection into a single value. The fundamental "aggregate" primitive.
Collapses N elements into 1 result through successive application of a reducer function.
"""

from typing import TypeVar, Callable, Iterable, Optional, Union, Awaitable
import asyncio
import functools

A = TypeVar('A')
B = TypeVar('B')

_SENTINEL = object()


def reduce(
    reducer: Callable[[B, A, int], B],
    initial_value: Union[B, object] = _SENTINEL
) -> Callable[[Iterable[A]], B]:
    """
    Create a reducer function that accumulates a collection into a single value.

    Args:
        reducer: Function(accumulator, element, index) → new_accumulator
        initial_value: Starting accumulator value (optional).
                       If omitted, uses first element as initial value.

    Returns:
        Function that accepts a collection and returns the accumulated result.

    Raises:
        TypeError: If no initial_value and collection is empty.

    Example:
        >>> sum_reducer = reduce(lambda acc, x, i: acc + x, 0)
        >>> sum_reducer([1, 2, 3, 4, 5])
        15

        >>> product = reduce(lambda acc, x, i: acc * x)
        >>> product([2, 3, 4])
        24
    """
    def reducer_fn(collection: Iterable[A]) -> B:
        items = list(collection)

        if initial_value is _SENTINEL:
            # No initial value — first element becomes accumulator
            if len(items) == 0:
                raise TypeError(
                    "reduce() of empty sequence with no initial value"
                )
            if len(items) == 1:
                return items[0]
            acc = items[0]
            start_index = 1
        else:
            acc = initial_value
            start_index = 0

        for i, item in enumerate(items[start_index:], start=start_index):
            acc = reducer(acc, item, i)

        return acc

    return reducer_fn


def reduce_async(
    reducer: Union[
        Callable[[B, A, int], B],
        Callable[[B, A, int], Awaitable[B]]
    ],
    initial_value: Union[B, object] = _SENTINEL
) -> Callable[[Iterable[A]], Awaitable[B]]:
    """
    Async variant of reduce — awaits reducer for each step, sequential.

    Args:
        reducer: Sync or async function(accumulator, element, index) → new_accumulator
        initial_value: Starting accumulator value (optional).

    Returns:
        Async function that accepts a collection and returns the accumulated result.

    Raises:
        TypeError: If no initial_value and collection is empty.

    Example:
        >>> async def async_sum(acc, x, i):
        ...     await asyncio.sleep(0.001)
        ...     return acc + x
        >>> async_sum_reducer = reduce_async(async_sum, 0)
        >>> result = await async_sum_reducer([1, 2, 3])
        >>> print(result)
        6
    """
    async def async_reducer_fn(collection: Iterable[A]) -> B:
        items = list(collection)

        if initial_value is _SENTINEL:
            if len(items) == 0:
                raise TypeError(
                    "reduce() of empty sequence with no initial value"
                )
            if len(items) == 1:
                return items[0]
            acc = items[0]
            start_index = 1
        else:
            acc = initial_value
            start_index = 0

        for i, item in enumerate(items[start_index:], start=start_index):
            if asyncio.iscoroutinefunction(reducer):
                acc = await reducer(acc, item, i)
            else:
                acc = reducer(acc, item, i)

        return acc

    return async_reducer_fn


# Convenience: common reducer factories
def sum_reducer(initial: int = 0) -> Callable[[Iterable], int]:
    """Reducer that sums all numeric elements."""
    return reduce(lambda acc, x, i: acc + x, initial)


def count_reducer() -> Callable[[Iterable], int]:
    """Reducer that counts all elements."""
    return reduce(lambda acc, x, i: acc + 1, 0)


def group_by_reducer(key_fn: Callable[[A], str]) -> Callable[[Iterable[A]], dict]:
    """
    Reducer that groups elements by a key function.

    Args:
        key_fn: Function that returns a group key for each element.

    Returns:
        Function that groups a collection into a dict.

    Example:
        >>> group_by_parity = group_by_reducer(lambda x: 'even' if x % 2 == 0 else 'odd')
        >>> group_by_parity([1, 2, 3, 4, 5])
        {'odd': [1, 3, 5], 'even': [2, 4]}
    """
    def reducer_fn(acc: dict, item: A, i: int) -> dict:
        # Note: mutates accumulator dict in place for performance.
        # The initial value {} is created per-call so mutation is safe.
        key = key_fn(item)
        if key not in acc:
            acc[key] = []
        acc[key].append(item)
        return acc

    return reduce(reducer_fn, {})


__all__ = [
    'reduce',
    'reduce_async',
    'sum_reducer',
    'count_reducer',
    'group_by_reducer',
]
