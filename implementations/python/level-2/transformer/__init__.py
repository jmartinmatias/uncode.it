"""
transformer — Data Transformation Pipelines

Provides composable data transformers that chain naturally, enabling
readable ETL and data processing with batching and parallel capabilities.
"""

from typing import (
    Callable, TypeVar, Generic, Union, Any, Awaitable, 
    List, Dict, Optional, Tuple, Iterable, Iterator
)
from functools import reduce, wraps
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
import asyncio
import itertools
from dataclasses import dataclass

T = TypeVar('T')
U = TypeVar('U') 
V = TypeVar('V')

# Type aliases for cleaner signatures
TransformerFn = Callable[[T], U]
AsyncTransformerFn = Callable[[T], Awaitable[U]]
BatchFn = Callable[[List[T]], List[U]]
AsyncBatchFn = Callable[[List[T]], Awaitable[List[U]]]

class TransformationError(Exception):
    """Exception raised when transformation fails."""
    pass

def transform(input_data: T, fn: TransformerFn[T, U]) -> U:
    """
    Apply transformation function to input data.
    
    Args:
        input_data: Data to transform
        fn: Transformation function
        
    Returns:
        Transformed data
        
    Example:
        >>> transform('{"key": "value"}', json.loads)
        {'key': 'value'}
    """
    return fn(input_data)

def pipe(value: T, *fns: Callable) -> Any:
    """
    Apply transformers sequentially in a pipeline.
    
    Args:
        value: Initial value
        fns: Transformation functions to apply in order
        
    Returns:
        Result after applying all transformations
        
    Example:
        >>> pipe("  hello world  ", str.strip, str.upper, len)
        11
    """
    return reduce(lambda acc, fn: fn(acc), fns, value)

def batch(data: Iterable[T], size: int, batch_fn: BatchFn[T, U]) -> List[U]:
    """
    Transform data in batches of specified size.
    
    Args:
        data: Iterable data to process
        size: Size of each batch
        batch_fn: Function that processes a batch of items
        
    Returns:
        List of results from processing each batch
        
    Example:
        >>> def sum_batch(numbers):
        ...     return [sum(numbers)]
        >>> batch([1, 2, 3, 4, 5, 6], 3, sum_batch)
        [6, 15]  # [sum([1,2,3]), sum([4,5,6])]
    """
    if size <= 0:
        raise ValueError("Batch size must be positive")
    
    results = []
    data_list = list(data) if not isinstance(data, list) else data
    
    for i in range(0, len(data_list), size):
        batch_data = data_list[i:i + size]
        batch_result = batch_fn(batch_data)
        if isinstance(batch_result, list):
            results.extend(batch_result)
        else:
            results.append(batch_result)
    
    return results

def parallel(
    data: Iterable[T], 
    transform_fn: TransformerFn[T, U], 
    concurrency: int = 4,
    use_processes: bool = False
) -> List[U]:
    """
    Transform data with parallel execution and concurrency limit.
    
    Args:
        data: Iterable data to process
        transform_fn: Function to apply to each item
        concurrency: Maximum number of concurrent executions
        use_processes: Use ProcessPoolExecutor instead of ThreadPoolExecutor
        
    Returns:
        List of transformed results in original order
        
    Example:
        >>> def expensive_transform(x):
        ...     time.sleep(0.1)  # Simulate expensive operation
        ...     return x * 2
        >>> parallel([1, 2, 3, 4], expensive_transform, concurrency=2)
        [2, 4, 6, 8]
    """
    if concurrency <= 0:
        raise ValueError("Concurrency must be positive")
    
    data_list = list(data)
    if not data_list:
        return []
    
    # For small datasets, just execute sequentially
    if len(data_list) <= concurrency:
        return [transform_fn(item) for item in data_list]
    
    executor_class = ProcessPoolExecutor if use_processes else ThreadPoolExecutor
    
    with executor_class(max_workers=concurrency) as executor:
        # Submit all tasks
        futures = {executor.submit(transform_fn, item): i for i, item in enumerate(data_list)}
        
        # Collect results in order
        results = [None] * len(data_list)
        for future in as_completed(futures):
            index = futures[future]
            try:
                results[index] = future.result()
            except Exception as e:
                raise TransformationError(f"Error processing item {index}: {str(e)}")
    
    return results

async def parallel_async(
    data: Iterable[T],
    async_transform_fn: AsyncTransformerFn[T, U],
    concurrency: int = 4
) -> List[U]:
    """
    Transform data with async parallel execution and concurrency limit.
    
    Args:
        data: Iterable data to process
        async_transform_fn: Async function to apply to each item
        concurrency: Maximum number of concurrent executions
        
    Returns:
        List of transformed results in original order
        
    Example:
        >>> async def async_transform(x):
        ...     await asyncio.sleep(0.1)
        ...     return x * 2
        >>> await parallel_async([1, 2, 3, 4], async_transform, concurrency=2)
        [2, 4, 6, 8]
    """
    data_list = list(data)
    if not data_list:
        return []
    
    semaphore = asyncio.Semaphore(concurrency)
    
    async def bounded_transform(item: T, index: int) -> Tuple[int, U]:
        async with semaphore:
            result = await async_transform_fn(item)
            return index, result
    
    # Create all tasks
    tasks = [
        bounded_transform(item, i) 
        for i, item in enumerate(data_list)
    ]
    
    # Execute all tasks
    indexed_results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Sort results by original index and extract values
    results = [None] * len(data_list)
    for indexed_result in indexed_results:
        if isinstance(indexed_result, Exception):
            raise TransformationError(f"Async transformation failed: {str(indexed_result)}")
        index, result = indexed_result
        results[index] = result
    
    return results

def map_transformer(transformer_fn: TransformerFn[T, U], compose_fn: TransformerFn[U, V]) -> TransformerFn[T, V]:
    """
    Compose transformers into a single transformation function.
    
    Args:
        transformer_fn: First transformation to apply
        compose_fn: Second transformation to apply to the result
        
    Returns:
        Combined transformer function
        
    Example:
        >>> parse_and_upper = map_transformer(json.loads, lambda d: d['name'].upper())
        >>> parse_and_upper('{"name": "alice"}')
        'ALICE'
    """
    def composed_transformer(input_data: T) -> V:
        intermediate = transformer_fn(input_data)
        return compose_fn(intermediate)
    
    return composed_transformer

def batch_parallel(
    data: Iterable[T],
    batch_size: int,
    batch_fn: BatchFn[T, U],
    concurrency: int = 4,
    use_processes: bool = False
) -> List[U]:
    """
    Combine batching with parallel processing for optimal throughput.
    
    Args:
        data: Iterable data to process
        batch_size: Size of each batch
        batch_fn: Function to process each batch
        concurrency: Number of batches to process concurrently
        use_processes: Use ProcessPoolExecutor instead of ThreadPoolExecutor
        
    Returns:
        List of results from processing all batches
        
    Example:
        >>> def process_batch(numbers):
        ...     return [sum(numbers)]
        >>> batch_parallel([1,2,3,4,5,6,7,8], batch_size=2, batch_fn=process_batch)
        [3, 7, 11, 15]  # [sum([1,2]), sum([3,4]), sum([5,6]), sum([7,8])]
    """
    data_list = list(data)
    if not data_list:
        return []
    
    # Create batches
    batches = [
        data_list[i:i + batch_size] 
        for i in range(0, len(data_list), batch_size)
    ]
    
    # Process batches in parallel
    def process_single_batch(batch_data: List[T]) -> List[U]:
        result = batch_fn(batch_data)
        return result if isinstance(result, list) else [result]
    
    batch_results = parallel(batches, process_single_batch, concurrency, use_processes)
    
    # Flatten results
    final_results = []
    for batch_result in batch_results:
        if isinstance(batch_result, list):
            final_results.extend(batch_result)
        else:
            final_results.append(batch_result)
    
    return final_results

class ChainableTransformer:
    """
    A chainable transformer that supports method chaining for fluent APIs.
    
    Example:
        >>> transformer = ChainableTransformer([1, 2, 3, 4])
        >>> result = transformer.map(lambda x: x * 2).filter(lambda x: x > 4).to_list()
        >>> result
        [6, 8]
    """
    
    def __init__(self, data: Iterable[T]):
        self._data = data
        self._transformations: List[Callable] = []
    
    def map(self, fn: Callable[[T], U]) -> 'ChainableTransformer':
        """Apply transformation to each element."""
        _builtin_map = __builtins__['map'] if isinstance(__builtins__, dict) else getattr(__builtins__, 'map')
        new_transformer = ChainableTransformer(self._data)
        new_transformer._transformations = self._transformations + [
            lambda iterable, _fn=fn: _builtin_map(_fn, iterable)
        ]
        return new_transformer

    def filter(self, predicate: Callable[[T], bool]) -> 'ChainableTransformer':
        """Filter elements based on predicate."""
        _builtin_filter = __builtins__['filter'] if isinstance(__builtins__, dict) else getattr(__builtins__, 'filter')
        new_transformer = ChainableTransformer(self._data)
        new_transformer._transformations = self._transformations + [
            lambda iterable, _pred=predicate: _builtin_filter(_pred, iterable)
        ]
        return new_transformer
    
    def batch(self, size: int) -> 'ChainableTransformer':
        """Group elements into batches."""
        def batch_transform(iterable):
            data_list = list(iterable)
            for i in range(0, len(data_list), size):
                yield data_list[i:i + size]
        
        new_transformer = ChainableTransformer(self._data)
        new_transformer._transformations = self._transformations + [batch_transform]
        return new_transformer
    
    def parallel(self, transform_fn: Callable[[T], U], concurrency: int = 4) -> 'ChainableTransformer':
        """Apply transformation with parallel execution."""
        def parallel_transform(iterable):
            data_list = list(iterable)
            return parallel(data_list, transform_fn, concurrency)
        
        new_transformer = ChainableTransformer(self._data)
        new_transformer._transformations = self._transformations + [parallel_transform]
        return new_transformer
    
    def to_list(self) -> List[Any]:
        """Execute all transformations and return as list."""
        result = self._data
        for transformation in self._transformations:
            result = transformation(result)
        return list(result)
    
    def to_iterator(self) -> Iterator[Any]:
        """Execute all transformations and return as iterator."""
        result = self._data
        for transformation in self._transformations:
            result = transformation(result)
        return iter(result)
    
    def reduce(self, fn: Callable[[Any, Any], Any], initial: Any = None) -> Any:
        """Reduce the transformed data to a single value."""
        result_iter = self.to_iterator()
        if initial is not None:
            return reduce(fn, result_iter, initial)
        return reduce(fn, result_iter)

# Utility functions for common transformations
def safe_transform(transform_fn: TransformerFn[T, U], default: U = None) -> TransformerFn[T, Union[U, Any]]:
    """
    Wrap transformer to handle exceptions safely.
    
    Args:
        transform_fn: Transformation function that might raise exceptions
        default: Default value to return on exception
        
    Returns:
        Safe transformer that returns default on exception
        
    Example:
        >>> safe_int = safe_transform(int, 0)
        >>> safe_int("42")  # Returns 42
        >>> safe_int("abc")  # Returns 0
    """
    def safe_wrapper(input_data: T) -> Union[U, Any]:
        try:
            return transform_fn(input_data)
        except Exception:
            return default
    
    return safe_wrapper

def null_safe_transform(transform_fn: TransformerFn[T, U]) -> TransformerFn[Optional[T], Optional[U]]:
    """
    Wrap transformer to handle None/null values safely.
    
    Args:
        transform_fn: Transformation function
        
    Returns:
        Transformer that returns None for None input, otherwise applies transformation
        
    Example:
        >>> safe_upper = null_safe_transform(str.upper)
        >>> safe_upper("hello")  # Returns "HELLO"
        >>> safe_upper(None)     # Returns None
    """
    def null_safe_wrapper(input_data: Optional[T]) -> Optional[U]:
        if input_data is None:
            return None
        return transform_fn(input_data)
    
    return null_safe_wrapper

# Convenience function for creating chainable transformers
def chainable(data: Iterable[T]) -> ChainableTransformer:
    """Create a chainable transformer for fluent API usage."""
    return ChainableTransformer(data)

# Aliases for common naming patterns
map_ = map_transformer

__all__ = [
    'TransformerFn', 'AsyncTransformerFn', 'BatchFn', 'AsyncBatchFn',
    'TransformationError',
    'transform', 'pipe', 'batch', 'parallel', 'parallel_async',
    'map_transformer', 'batch_parallel',
    'ChainableTransformer', 'chainable',
    'safe_transform', 'null_safe_transform',
    'map_'
]