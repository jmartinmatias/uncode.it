"""
Filter collection primitive.

Keep only elements that satisfy a predicate. The fundamental "select subset" primitive.
Preserves element values, reduces collection size.
"""

from typing import TypeVar, Callable, Iterable, List, Union, Awaitable, Optional
import asyncio

T = TypeVar('T')


def filter(predicate: Callable[[T, Optional[int]], bool]) -> Callable[[Iterable[T]], List[T]]:
    """
    Create a filter function that keeps elements matching predicate.

    Args:
        predicate: Function that tests elements (receives element and optional index)

    Returns:
        Function that filters collections using predicate

    Example:
        >>> is_even = filter(lambda x, i=None: x % 2 == 0)
        >>> is_even([1, 2, 3, 4, 5, 6])
        [2, 4, 6]
        >>> 
        >>> first_three = filter(lambda x, i: i < 3 if i is not None else True)
        >>> first_three([10, 20, 30, 40, 50])
        [10, 20, 30]
    
    Note:
        - Predicate receives (element, index) where index is optional
        - Returns truthy, not strict boolean
        - Does not mutate original collection
        - Empty collection returns empty collection
        - No matches returns empty collection
    """
    def filterer(collection: Iterable[T]) -> List[T]:
        result = []
        
        for index, item in enumerate(collection):
            try:
                # Handle predicates that don't accept index
                try:
                    is_match = predicate(item, index)
                except TypeError:
                    # Fallback for predicates that only accept one argument
                    is_match = predicate(item)
                
                # Use truthy evaluation, not strict boolean
                if is_match:
                    result.append(item)
            except Exception:
                # If predicate throws on any element, filter throws
                raise
        
        return result
    
    return filterer


def filter_async(predicate: Union[Callable[[T, Optional[int]], bool], Callable[[T, Optional[int]], Awaitable[bool]]]) -> Callable[[Iterable[T]], Awaitable[List[T]]]:
    """
    Async version of filter for async predicates.

    Args:
        predicate: Sync or async function that tests elements

    Returns:
        Async function that filters collections using predicate

    Example:
        >>> async def is_valid_async(x, i=None):
        ...     await asyncio.sleep(0.001)  # Simulate async check
        ...     return x > 0
        >>> filterer = filter_async(is_valid_async)
        >>> result = await filterer([-1, 2, -3, 4, 5])
        >>> print(result)
        [2, 4, 5]
    """
    async def async_filterer(collection: Iterable[T]) -> List[T]:
        result = []
        
        for index, item in enumerate(collection):
            try:
                # Handle both sync and async predicates
                try:
                    if asyncio.iscoroutinefunction(predicate):
                        is_match = await predicate(item, index)
                    else:
                        is_match = predicate(item, index)
                except TypeError:
                    # Fallback for predicates that only accept one argument
                    if asyncio.iscoroutinefunction(predicate):
                        is_match = await predicate(item)
                    else:
                        is_match = predicate(item)
                
                # Use truthy evaluation
                if is_match:
                    result.append(item)
            except Exception:
                # If predicate throws, propagate the error
                raise
        
        return result
    
    return async_filterer


# Convenience functions for common filtering patterns
def filter_truthy() -> Callable[[Iterable[T]], List[T]]:
    """
    Filter to keep only truthy values.

    Returns:
        Function that keeps truthy elements

    Example:
        >>> keep_truthy = filter_truthy()
        >>> keep_truthy([0, 1, "", "hello", None, [], [1], False, True])
        [1, 'hello', [1], True]
    """
    return filter(lambda x, i=None: bool(x))


def filter_not_none() -> Callable[[Iterable[T]], List[T]]:
    """
    Filter to keep only non-None values.

    Returns:
        Function that keeps non-None elements

    Example:
        >>> keep_non_none = filter_not_none()
        >>> keep_non_none([1, None, "hello", None, 0, False])
        [1, 'hello', 0, False]
    """
    return filter(lambda x, i=None: x is not None)


def filter_type(target_type: type) -> Callable[[Iterable], List]:
    """
    Filter to keep only elements of a specific type.

    Args:
        target_type: Type to filter for

    Returns:
        Function that keeps elements of target_type

    Example:
        >>> keep_strings = filter_type(str)
        >>> keep_strings([1, "hello", 3.14, "world", None])
        ['hello', 'world']
        >>> 
        >>> keep_numbers = filter_type((int, float))
        >>> keep_numbers([1, "hello", 3.14, "world", 42])
        [1, 3.14, 42]
    """
    return filter(lambda x, i=None: isinstance(x, target_type))


def filter_unique() -> Callable[[Iterable[T]], List[T]]:
    """
    Filter to keep only unique elements (first occurrence).

    Returns:
        Function that keeps unique elements in order of first appearance

    Example:
        >>> keep_unique = filter_unique()
        >>> keep_unique([1, 2, 1, 3, 2, 4, 1])
        [1, 2, 3, 4]
    """
    def unique_filterer(collection: Iterable[T]) -> List[T]:
        seen = set()
        result = []
        
        for item in collection:
            if item not in seen:
                seen.add(item)
                result.append(item)
        
        return result
    
    return unique_filterer


def filter_by_attribute(attr_name: str, value) -> Callable[[Iterable], List]:
    """
    Filter to keep elements where attribute equals value.

    Args:
        attr_name: Name of attribute to check
        value: Value that attribute should equal

    Returns:
        Function that keeps elements with matching attribute

    Example:
        >>> users = [
        ...     {'name': 'Alice', 'active': True},
        ...     {'name': 'Bob', 'active': False},
        ...     {'name': 'Charlie', 'active': True}
        ... ]
        >>> active_users = filter_by_attribute('active', True)
        >>> active_users(users)
        [{'name': 'Alice', 'active': True}, {'name': 'Charlie', 'active': True}]
    """
    def attr_filterer(collection: Iterable) -> List:
        result = []
        
        for item in collection:
            try:
                if isinstance(item, dict):
                    attr_value = item.get(attr_name)
                else:
                    attr_value = getattr(item, attr_name, None)
                
                if attr_value == value:
                    result.append(item)
            except (AttributeError, KeyError):
                # Skip items that don't have the attribute
                continue
        
        return result
    
    return attr_filterer


def filter_range(min_val=None, max_val=None) -> Callable[[Iterable], List]:
    """
    Filter to keep elements within a numeric range.

    Args:
        min_val: Minimum value (inclusive), None for no minimum
        max_val: Maximum value (inclusive), None for no maximum

    Returns:
        Function that keeps elements within range

    Example:
        >>> in_range = filter_range(min_val=2, max_val=5)
        >>> in_range([1, 2, 3, 4, 5, 6, 7])
        [2, 3, 4, 5]
        >>> 
        >>> at_least_10 = filter_range(min_val=10)
        >>> at_least_10([5, 10, 15, 8, 20])
        [10, 15, 20]
    """
    def range_filterer(collection: Iterable) -> List:
        result = []
        
        for item in collection:
            try:
                # Check if item is within range
                if min_val is not None and item < min_val:
                    continue
                if max_val is not None and item > max_val:
                    continue
                result.append(item)
            except TypeError:
                # Skip items that can't be compared
                continue
        
        return result
    
    return range_filterer


# Composition helpers
def compose_filters(*filters: Callable[[Iterable[T]], List[T]]) -> Callable[[Iterable[T]], List[T]]:
    """
    Compose multiple filters into a single filter.

    Args:
        *filters: Filter functions to compose

    Returns:
        Function that applies all filters in sequence

    Example:
        >>> positive = filter(lambda x, i=None: x > 0)
        >>> even = filter(lambda x, i=None: x % 2 == 0)
        >>> small = filter(lambda x, i=None: x < 10)
        >>> 
        >>> combined = compose_filters(positive, even, small)
        >>> combined([-2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12])
        [2, 4, 6, 8]
    """
    def composed_filter(collection: Iterable[T]) -> List[T]:
        result = collection
        for filter_func in filters:
            result = filter_func(result)
        return result
    
    return composed_filter


__all__ = [
    'filter',
    'filter_async',
    'filter_truthy',
    'filter_not_none',
    'filter_type',
    'filter_unique',
    'filter_by_attribute',
    'filter_range',
    'compose_filters'
]