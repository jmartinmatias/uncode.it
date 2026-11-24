"""
batch — Batching/Chunking Operations

Provides utilities for splitting data into chunks, processing in batches,
and taking subsets. All operations are lazy where possible and use
``itertools`` for optimal performance.
"""

from __future__ import annotations

from typing import Any, Awaitable, Callable, Iterator, List, Sequence, TypeVar
import asyncio
import inspect
from itertools import islice

T = TypeVar('T')
U = TypeVar('U')

# Type aliases for clarity
BatchProcessor = Callable[[List[T]], Awaitable[U]]
SyncBatchProcessor = Callable[[List[T]], U]


def batch(items: Sequence[T], batch_size: int) -> List[List[T]]:
    """Split a sequence into chunks of specified size.

    Args:
        items: The sequence to split into batches.
        batch_size: Size of each batch (must be > 0).

    Returns:
        List of batches, where each batch is a list of items.

    Raises:
        ValueError: If batch_size <= 0.

    Examples:
        >>> batch([1, 2, 3, 4, 5], 2)
        [[1, 2], [3, 4], [5]]

        >>> batch([], 3)
        []
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")

    if not items:
        return []

    return [
        list(items[i:i + batch_size])
        for i in range(0, len(items), batch_size)
    ]


async def batch_by(
    items: Sequence[T],
    batch_size: int,
    process_fn: BatchProcessor[T, U],
    concurrent: bool = False,
) -> List[U]:
    """Process items in batches, one batch at a time.

    Each batch is finished before the next one starts, and the first batch that
    fails ends the run: its error comes out and no later batch is worked on.
    This is the rule proved in Lean and what TypeScript and Go do. (Until
    24 Nov 2026 every batch was started at once and a failure did not stop the
    others.) To work on batches at the same time on purpose, pass
    ``concurrent=True``: results still come back in batch order.

    ``process_fn`` may be an async function or a plain one.

    Args:
        items: The sequence to process in batches.
        batch_size: Size of each batch (must be > 0).
        process_fn: Async function that processes a batch of items.

    Returns:
        List of results from processing each batch.

    Raises:
        ValueError: If batch_size <= 0.

    Examples:
        >>> async def process(b):
        ...     return sum(b)
        >>> await batch_by([1, 2, 3, 4, 5], 2, process)
        [3, 7, 5]
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")

    if not items:
        return []

    batches = batch(items, batch_size)
    async def run(b: List[T]) -> U:
        out = process_fn(b)
        if inspect.isawaitable(out):
            out = await out
        return out  # type: ignore[return-value]

    if concurrent:
        return list(await asyncio.gather(*(run(b) for b in batches)))
    results: List[U] = []
    for b in batches:
        results.append(await run(b))
    return results


def batch_by_sync(
    items: Sequence[T],
    batch_size: int,
    process_fn: SyncBatchProcessor[T, U],
) -> List[U]:
    """Process items in batches synchronously.

    Args:
        items: The sequence to process in batches.
        batch_size: Size of each batch (must be > 0).
        process_fn: Synchronous function that processes a batch of items.

    Returns:
        List of results from processing each batch.

    Raises:
        ValueError: If batch_size <= 0.

    Examples:
        >>> batch_by_sync([1, 2, 3, 4, 5], 2, lambda b: sum(b))
        [3, 7, 5]
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")

    if not items:
        return []

    return [process_fn(b) for b in batch(items, batch_size)]


def take(items: Sequence[T], n: int) -> List[T]:
    """Take the first *n* items from a sequence.

    Args:
        items: The sequence to take items from.
        n: Number of items to take (must be >= 0).

    Returns:
        List containing the first *n* items, or all items if ``len(items) < n``.

    Raises:
        ValueError: If *n* < 0.

    Examples:
        >>> take([1, 2, 3, 4, 5], 3)
        [1, 2, 3]

        >>> take(['a', 'b'], 5)
        ['a', 'b']
    """
    if n < 0:
        raise ValueError("n must be >= 0")

    return list(islice(items, n))


def take_while(items: Sequence[T], predicate: Callable[[T], bool]) -> List[T]:
    """Take items while *predicate* returns ``True``.

    Args:
        items: The sequence to take items from.
        predicate: Function that returns ``True`` for items to keep.

    Returns:
        List of items taken while predicate was true.

    Examples:
        >>> take_while([1, 2, 3, 4, 1], lambda x: x < 4)
        [1, 2, 3]
    """
    result: List[T] = []
    for item in items:
        if not predicate(item):
            break
        result.append(item)
    return result


def skip(items: Sequence[T], n: int) -> List[T]:
    """Skip the first *n* items and return the rest.

    Args:
        items: The sequence to skip items from.
        n: Number of items to skip (must be >= 0).

    Returns:
        List containing items after skipping the first *n*.

    Raises:
        ValueError: If *n* < 0.

    Examples:
        >>> skip([1, 2, 3, 4, 5], 2)
        [3, 4, 5]

        >>> skip(['a', 'b'], 5)
        []
    """
    if n < 0:
        raise ValueError("n must be >= 0")

    return list(items[n:])


def chunk_by(items: Sequence[T], key_fn: Callable[[T], Any]) -> List[List[T]]:
    """Group consecutive items that share the same key.

    Args:
        items: The sequence to chunk.
        key_fn: Function that returns a grouping key for each element.

    Returns:
        List of chunks where each chunk contains consecutive items
        with the same key.

    Examples:
        >>> chunk_by([1, 1, 2, 2, 2, 3, 1], lambda x: x)
        [[1, 1], [2, 2, 2], [3], [1]]
    """
    if not items:
        return []

    chunks: List[List[T]] = []
    current_chunk: List[T] = [items[0]]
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
        items: The sequence to create windows from.
        window_size: Size of each window (must be > 0).
        step: Step size between windows (must be > 0).

    Returns:
        List of windows, each containing *window_size* items.

    Raises:
        ValueError: If *window_size* <= 0 or *step* <= 0.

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

    n = len(items)
    if n < window_size:
        return []

    return [
        list(items[i:i + window_size])
        for i in range(0, n - window_size + 1, step)
    ]


def batch_iter(items: Sequence[T], batch_size: int) -> Iterator[List[T]]:
    """Yield batches of items lazily.

    Args:
        items: The sequence to iterate over in batches.
        batch_size: Size of each batch (must be > 0).

    Yields:
        Lists of items, each containing at most *batch_size* items.

    Raises:
        ValueError: If *batch_size* <= 0.

    Examples:
        >>> list(batch_iter([1, 2, 3, 4, 5], 2))
        [[1, 2], [3, 4], [5]]
    """
    if batch_size <= 0:
        raise ValueError("batch_size must be greater than 0")

    for i in range(0, len(items), batch_size):
        yield list(items[i:i + batch_size])


# Backwards-compatibility alias
batchBy = batch_by

__all__ = [
    'batch', 'batch_by', 'batch_by_sync',
    'take', 'take_while', 'skip',
    'chunk_by', 'windowed', 'batch_iter',
    'BatchProcessor', 'SyncBatchProcessor',
]
