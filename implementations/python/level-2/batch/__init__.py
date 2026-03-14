"""
batch — Batching/Chunking Operations

Provides utilities for splitting data into chunks, processing in batches, and taking subsets.
"""

from typing import Any, Awaitable, Callable, Iterator, List, Sequence, TypeVar
import asyncio
from itertools import islice

T = TypeVar('T')
U = TypeVar('U')

# Type aliases for clarity
BatchProcessor = Callable[[List[T]], Awaitable[U]]
SyncBatchProcessor = Callable[[List[T]], U]


def batch(items: Sequence[T], batch_size: int) -> List[List[T]]:
    """Split a sequence into chunks of specified size.
    
    Args:
        items: The sequence to split into batches
        batch_size: Size of each batch (must be > 0)
        
    Returns:
        List of batches, where each batch is a list of items
        
    Raises:
        ValueError: If batch_size <= 0
        
    Examples:
        >>> batch([1, 2, 3, 4, 5], 2)
        [[1, 2], [3, 4], [5]]
        
        >>> batch(['a', 'b', 'c', 'd', 'e', 'f'], 3)
        [['a', 'b', 'c'], ['d', 'e', 'f']]
        
        >>> batch([], 3)
        []
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")
    
    if not items:
        return []
    
    batches = []
    for i in range(0, len(items), batch_size):
        batch_items = items[i:i + batch_size]
        batches.append(list(batch_items))
    
    return batches


async def batch_by(
    items: Sequence[T], 
    batch_size: int, 
    process_fn: BatchProcessor[T, U]
) -> List[U]:
    """Process items in batches with async concurrency control.
    
    Args:
        items: The sequence to process in batches
        batch_size: Size of each batch (must be > 0)
        process_fn: Async function that processes a batch of items
        
    Returns:
        List of results from processing each batch
        
    Raises:
        ValueError: If batch_size <= 0
        
    Examples:
        >>> async def process_batch(batch_items):
        ...     return sum(batch_items)
        >>> 
        >>> await batch_by([1, 2, 3, 4, 5], 2, process_batch)
        [3, 7, 5]  # [1+2, 3+4, 5]
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")
    
    if not items:
        return []
    
    batches = batch(items, batch_size)
    
    # Process all batches concurrently
    tasks = [process_fn(batch_items) for batch_items in batches]
    results = await asyncio.gather(*tasks)
    
    return list(results)


def batch_by_sync(
    items: Sequence[T], 
    batch_size: int, 
    process_fn: SyncBatchProcessor[T, U]
) -> List[U]:
    """Process items in batches synchronously.
    
    Args:
        items: The sequence to process in batches
        batch_size: Size of each batch (must be > 0)
        process_fn: Synchronous function that processes a batch of items
        
    Returns:
        List of results from processing each batch
        
    Raises:
        ValueError: If batch_size <= 0
        
    Examples:
        >>> batch_by_sync([1, 2, 3, 4, 5], 2, lambda b: sum(b))
        [3, 7, 5]  # [1+2, 3+4, 5]
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")
    
    if not items:
        return []
    
    batches = batch(items, batch_size)
    return [process_fn(batch_items) for batch_items in batches]


def take(items: Sequence[T], n: int) -> List[T]:
    """Take the first n items from a sequence.
    
    Args:
        items: The sequence to take items from
        n: Number of items to take (must be >= 0)
        
    Returns:
        List containing the first n items, or all items if len(items) < n
        
    Raises:
        ValueError: If n < 0
        
    Examples:
        >>> take([1, 2, 3, 4, 5], 3)
        [1, 2, 3]
        
        >>> take(['a', 'b'], 5)
        ['a', 'b']
        
        >>> take([1, 2, 3], 0)
        []
    """
    if n < 0:
        raise ValueError("n must be >= 0")
    
    if n == 0 or not items:
        return []
    
    return list(items[:n])


def take_while(items: Sequence[T], predicate: Callable[[T], bool]) -> List[T]:
    """Take items while predicate is true.
    
    Args:
        items: The sequence to take items from
        predicate: Function that returns True for items to take
        
    Returns:
        List of items taken while predicate was true
        
    Examples:
        >>> take_while([1, 2, 3, 4, 1], lambda x: x < 4)
        [1, 2, 3]
        
        >>> take_while(['a', 'b', 'A', 'c'], lambda x: x.islower())
        ['a', 'b']
    """
    result = []
    for item in items:
        if predicate(item):
            result.append(item)
        else:
            break
    return result


def skip(items: Sequence[T], n: int) -> List[T]:
    """Skip the first n items and return the rest.
    
    Args:
        items: The sequence to skip items from
        n: Number of items to skip (must be >= 0)
        
    Returns:
        List containing items after skipping the first n
        
    Raises:
        ValueError: If n < 0
        
    Examples:
        >>> skip([1, 2, 3, 4, 5], 2)
        [3, 4, 5]
        
        >>> skip(['a', 'b'], 5)
        []
    """
    if n < 0:
        raise ValueError("n must be >= 0")
    
    if n == 0:
        return list(items)
    
    return list(items[n:])


def chunk_by(items: Sequence[T], key_fn: Callable[[T], Any]) -> List[List[T]]:
    """Group consecutive items by a key function.
    
    Args:
        items: The sequence to chunk
        key_fn: Function that returns a key for grouping
        
    Returns:
        List of chunks where each chunk contains consecutive items with the same key
        
    Examples:
        >>> chunk_by([1, 1, 2, 2, 2, 3, 1], lambda x: x)
        [[1, 1], [2, 2, 2], [3], [1]]
        
        >>> chunk_by(['apple', 'ant', 'banana', 'berry'], lambda x: x[0])
        [['apple', 'ant'], ['banana', 'berry']]
    """
    if not items:
        return []
    
    chunks = []
    current_chunk = [items[0]]
    current_key = key_fn(items[0])
    
    for item in items[1:]:
        item_key = key_fn(item)
        if item_key == current_key:
            current_chunk.append(item)
        else:
            chunks.append(current_chunk)
            current_chunk = [item]
            current_key = item_key
    
    chunks.append(current_chunk)
    return chunks


def windowed(items: Sequence[T], window_size: int, step: int = 1) -> List[List[T]]:
    """Create sliding windows over a sequence.
    
    Args:
        items: The sequence to create windows from
        window_size: Size of each window (must be > 0)
        step: Step size between windows (must be > 0)
        
    Returns:
        List of windows, each containing window_size items
        
    Raises:
        ValueError: If window_size <= 0 or step <= 0
        
    Examples:
        >>> windowed([1, 2, 3, 4, 5], 3)
        [[1, 2, 3], [2, 3, 4], [3, 4, 5]]
        
        >>> windowed([1, 2, 3, 4, 5], 3, 2)
        [[1, 2, 3], [3, 4, 5]]
    """
    if window_size <= 0:
        raise ValueError("window_size must be > 0")
    if step <= 0:
        raise ValueError("step must be > 0")
    
    if len(items) < window_size:
        return []
    
    windows = []
    for i in range(0, len(items) - window_size + 1, step):
        window = list(items[i:i + window_size])
        windows.append(window)
    
    return windows


def batch_iter(items: Sequence[T], batch_size: int) -> Iterator[List[T]]:
    """Create an iterator that yields batches of items.
    
    Args:
        items: The sequence to iterate over in batches
        batch_size: Size of each batch (must be > 0)
        
    Yields:
        Lists of items, each containing at most batch_size items
        
    Raises:
        ValueError: If batch_size <= 0
        
    Examples:
        >>> list(batch_iter([1, 2, 3, 4, 5], 2))
        [[1, 2], [3, 4], [5]]
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")
    
    for i in range(0, len(items), batch_size):
        yield list(items[i:i + batch_size])


# Backwards compatibility alias (keeping the more Pythonic name as primary)
batchBy = batch_by

__all__ = [
    'batch', 'batch_by', 'batch_by_sync',
    'take', 'take_while', 'skip',
    'chunk_by', 'windowed', 'batch_iter',
    'BatchProcessor', 'SyncBatchProcessor',
]