"""
Map transformation primitive.

Apply a transformation function to each element in a collection.
The fundamental "transform all" primitive. Preserves collection structure, changes element values.
"""

from typing import TypeVar, Callable, Iterable, List, Union, Awaitable, Optional
import asyncio

T = TypeVar('T')
U = TypeVar('U')


def map(fn: Callable[[T, Optional[int]], U]) -> Callable[[Iterable[T]], List[U]]:
    """
    Create a map function that transforms all elements using fn.

    Args:
        fn: Function to apply to each element (receives element and optional index)

    Returns:
        Function that transforms collections using fn

    Example:
        >>> double = map(lambda x, i=None: x * 2)
        >>> double([1, 2, 3, 4])
        [2, 4, 6, 8]
        >>> 
        >>> with_index = map(lambda x, i: f"{i}:{x}")
        >>> with_index(['a', 'b', 'c'])
        ['0:a', '1:b', '2:c']
    
    Note:
        - fn receives (element, index) where index is optional
        - Preserves collection length - N items in, N items out
        - Does not mutate original collection
        - If fn throws on any element, map throws (no partial results)
        - Empty collection returns empty collection
    """
    def mapper(collection: Iterable[T]) -> List[U]:
        result = []
        
        for index, item in enumerate(collection):
            try:
                # Handle functions that don't accept index
                try:
                    transformed = fn(item, index)
                except TypeError:
                    # Fallback for functions that only accept one argument
                    transformed = fn(item)
                
                result.append(transformed)
            except Exception:
                # If fn throws on any element, map throws
                raise
        
        return result
    
    return mapper


def map_async(fn: Union[Callable[[T, Optional[int]], U], Callable[[T, Optional[int]], Awaitable[U]]]) -> Callable[[Iterable[T]], Awaitable[List[U]]]:
    """
    Async version of map for async transformation functions.

    Args:
        fn: Sync or async function to apply to each element

    Returns:
        Async function that transforms collections using fn

    Example:
        >>> async def async_double(x, i=None):
        ...     await asyncio.sleep(0.001)  # Simulate async work
        ...     return x * 2
        >>> mapper = map_async(async_double)
        >>> result = await mapper([1, 2, 3])
        >>> print(result)
        [2, 4, 6]
    """
    async def async_mapper(collection: Iterable[T]) -> List[U]:
        result = []
        
        for index, item in enumerate(collection):
            try:
                # Handle both sync and async functions
                try:
                    if asyncio.iscoroutinefunction(fn):
                        transformed = await fn(item, index)
                    else:
                        transformed = fn(item, index)
                except TypeError:
                    # Fallback for functions that only accept one argument
                    if asyncio.iscoroutinefunction(fn):
                        transformed = await fn(item)
                    else:
                        transformed = fn(item)
                
                result.append(transformed)
            except Exception:
                # If fn throws, propagate the error
                raise
        
        return result
    
    return async_mapper


# Convenience functions for common transformations
def map_to_string() -> Callable[[Iterable], List[str]]:
    """
    Map function that converts all elements to strings.

    Returns:
        Function that converts elements to strings

    Example:
        >>> to_strings = map_to_string()
        >>> to_strings([1, 2.5, True, None])
        ['1', '2.5', 'True', 'None']
    """
    return map(lambda x, i=None: str(x))


def map_to_int() -> Callable[[Iterable], List[int]]:
    """
    Map function that converts all elements to integers.

    Returns:
        Function that converts elements to integers

    Example:
        >>> to_ints = map_to_int()
        >>> to_ints(['1', '2', '3'])
        [1, 2, 3]
    
    Note:
        Will raise ValueError for elements that can't be converted to int
    """
    return map(lambda x, i=None: int(x))


def map_to_float() -> Callable[[Iterable], List[float]]:
    """
    Map function that converts all elements to floats.

    Returns:
        Function that converts elements to floats

    Example:
        >>> to_floats = map_to_float()
        >>> to_floats(['1.5', '2', '3.14'])
        [1.5, 2.0, 3.14]
    """
    return map(lambda x, i=None: float(x))


def map_attribute(attr_name: str) -> Callable[[Iterable], List]:
    """
    Map function that extracts a specific attribute from each element.

    Args:
        attr_name: Name of attribute to extract

    Returns:
        Function that extracts attribute from each element

    Example:
        >>> users = [
        ...     {'name': 'Alice', 'age': 25},
        ...     {'name': 'Bob', 'age': 30}
        ... ]
        >>> get_names = map_attribute('name')
        >>> get_names(users)
        ['Alice', 'Bob']
        >>> 
        >>> class User:
        ...     def __init__(self, name): self.name = name
        >>> users = [User('Alice'), User('Bob')]
        >>> get_names = map_attribute('name')
        >>> get_names(users)
        ['Alice', 'Bob']
    """
    def attr_mapper(collection: Iterable) -> List:
        result = []
        
        for item in collection:
            try:
                if isinstance(item, dict):
                    value = item[attr_name]
                else:
                    value = getattr(item, attr_name)
                result.append(value)
            except (KeyError, AttributeError):
                raise AttributeError(f"Item does not have attribute '{attr_name}'")
        
        return result
    
    return attr_mapper


def map_method(method_name: str, *args, **kwargs) -> Callable[[Iterable], List]:
    """
    Map function that calls a specific method on each element.

    Args:
        method_name: Name of method to call
        *args: Arguments to pass to method
        **kwargs: Keyword arguments to pass to method

    Returns:
        Function that calls method on each element

    Example:
        >>> words = ['hello', 'WORLD', 'Python']
        >>> to_upper = map_method('upper')
        >>> to_upper(words)
        ['HELLO', 'WORLD', 'PYTHON']
        >>> 
        >>> numbers = ['  1  ', '  2  ', '  3  ']
        >>> strip_and_zfill = map_method('strip')  # First strip
        >>> # Then you can chain with another map for zfill
    """
    def method_mapper(collection: Iterable) -> List:
        result = []
        
        for item in collection:
            try:
                method = getattr(item, method_name)
                value = method(*args, **kwargs)
                result.append(value)
            except AttributeError:
                raise AttributeError(f"Item does not have method '{method_name}'")
        
        return result
    
    return method_mapper


def map_with_index() -> Callable[[Iterable[T]], List[tuple]]:
    """
    Map function that returns tuples of (index, element).

    Returns:
        Function that creates (index, element) tuples

    Example:
        >>> add_indices = map_with_index()
        >>> add_indices(['a', 'b', 'c'])
        [(0, 'a'), (1, 'b'), (2, 'c')]
    """
    return map(lambda x, i: (i, x))


def map_enumerate(start: int = 0) -> Callable[[Iterable[T]], List[tuple]]:
    """
    Map function that enumerates elements starting from a specific index.

    Args:
        start: Starting index value

    Returns:
        Function that creates (index, element) tuples

    Example:
        >>> enumerate_from_1 = map_enumerate(start=1)
        >>> enumerate_from_1(['a', 'b', 'c'])
        [(1, 'a'), (2, 'b'), (3, 'c')]
    """
    return map(lambda x, i: (i + start, x))


def map_safe(fn: Callable[[T], U], default_value: U = None) -> Callable[[Iterable[T]], List[U]]:
    """
    Map function that applies fn safely, returning default_value on errors.

    Args:
        fn: Function to apply (should only accept one argument)
        default_value: Value to use when fn raises an exception

    Returns:
        Function that applies fn safely

    Example:
        >>> safe_int = map_safe(int, default_value=0)
        >>> safe_int(['1', '2', 'invalid', '4'])
        [1, 2, 0, 4]
    """
    def safe_mapper(collection: Iterable[T]) -> List[U]:
        result = []
        
        for item in collection:
            try:
                transformed = fn(item)
                result.append(transformed)
            except Exception:
                result.append(default_value)
        
        return result
    
    return safe_mapper


def map_nested(fn: Callable[[T], U]) -> Callable[[Iterable[Iterable[T]]], List[List[U]]]:
    """
    Map function that applies fn to elements in nested collections.

    Args:
        fn: Function to apply to each nested element

    Returns:
        Function that transforms nested collections

    Example:
        >>> nested = [[1, 2], [3, 4, 5], [6]]
        >>> double_nested = map_nested(lambda x: x * 2)
        >>> double_nested(nested)
        [[2, 4], [6, 8, 10], [12]]
    """
    def nested_mapper(collection: Iterable[Iterable[T]]) -> List[List[U]]:
        inner_mapper = map(fn)
        outer_mapper = map(lambda inner_collection, i=None: inner_mapper(inner_collection))
        return outer_mapper(collection)
    
    return nested_mapper


# Composition helpers
def chain_maps(*mappers: Callable[[Iterable], List]) -> Callable[[Iterable], List]:
    """
    Chain multiple map functions together.

    Args:
        *mappers: Map functions to chain

    Returns:
        Function that applies all maps in sequence

    Example:
        >>> double = map(lambda x, i=None: x * 2)
        >>> to_string = map(lambda x, i=None: str(x))
        >>> add_prefix = map(lambda x, i=None: f"value_{x}")
        >>> 
        >>> chained = chain_maps(double, to_string, add_prefix)
        >>> chained([1, 2, 3])
        ['value_2', 'value_4', 'value_6']
    """
    def chained_mapper(collection: Iterable) -> List:
        result = collection
        for mapper in mappers:
            result = mapper(result)
        return result
    
    return chained_mapper


__all__ = [
    'map',
    'map_async',
    'map_to_string',
    'map_to_int',
    'map_to_float',
    'map_attribute',
    'map_method',
    'map_with_index',
    'map_enumerate',
    'map_safe',
    'map_nested',
    'chain_maps'
]