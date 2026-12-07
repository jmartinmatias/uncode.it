"""
transformer — Data Transformation Pipelines

Composable data transformers that chain naturally, enabling readable ETL
and data processing with batching and parallel capabilities.
"""

from __future__ import annotations

import asyncio
import inspect
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor, as_completed
from functools import reduce
from typing import (
    Any, Awaitable, Callable, Iterable, Iterator, List,
    Optional, Tuple, TypeVar, Union,
)

T = TypeVar('T')
U = TypeVar('U')
V = TypeVar('V')

# Type aliases
TransformerFn = Callable[[T], U]
AsyncTransformerFn = Callable[[T], Awaitable[U]]
BatchFn = Callable[[List[T]], List[U]]
AsyncBatchFn = Callable[[List[T]], Awaitable[List[U]]]


class TransformationError(Exception):
    """Raised when a transformation fails."""


# ── Core functions ───────────────────────────────────────────────────────

def transform(input_data: T, fn: TransformerFn[T, U]) -> U:
    """Apply *fn* to *input_data*.

    Example:
        >>> transform('{"a":1}', json.loads)
        {'a': 1}
    """
    return fn(input_data)


def pipe(value: T, *fns: Callable) -> Any:
    """Apply *fns* sequentially in a pipeline.

    Example:
        >>> pipe("  hello  ", str.strip, str.upper, len)
        5
    """
    return reduce(lambda acc, fn: fn(acc), fns, value)


def batch(data: Iterable[T], size: int, batch_fn: BatchFn[T, U]) -> List[U]:
    """Transform data in batches of *size*.

    Args:
        data: Items to process.
        size: Batch size (must be > 0).
        batch_fn: Processes a list of items, returns a list of results.

    Returns:
        Flattened list of results from all batches.
    """
    if size <= 0:
        raise ValueError("Batch size must be positive")

    data_list = list(data) if not isinstance(data, list) else data
    results: List[U] = []

    for i in range(0, len(data_list), size):
        chunk = data_list[i:i + size]
        result = batch_fn(chunk)
        if isinstance(result, list):
            results.extend(result)
        else:
            results.append(result)

    return results


def parallel(
    data: Iterable[T],
    transform_fn: TransformerFn[T, U],
    concurrency: int = 4,
    use_processes: bool = False,
) -> List[U]:
    """Transform items concurrently with a thread/process pool.

    Args:
        data: Items to process.
        transform_fn: Applied to each item.
        concurrency: Max concurrent workers.
        use_processes: Use processes instead of threads.

    Returns:
        Transformed results in original order.
    """
    if concurrency <= 0:
        raise ValueError("Concurrency must be positive")

    items = list(data)
    if not items:
        return []

    if len(items) <= concurrency:
        # Few enough to do in turn. A failure is reported the same way as from the pool.
        out: List[U] = []
        for idx, item in enumerate(items):
            try:
                out.append(transform_fn(item))
            except Exception as exc:
                raise TransformationError(f"Error processing item {idx}: {exc}") from exc
        return out

    pool_cls = ProcessPoolExecutor if use_processes else ThreadPoolExecutor

    with pool_cls(max_workers=concurrency) as executor:
        future_to_idx = {
            executor.submit(transform_fn, item): idx
            for idx, item in enumerate(items)
        }
        results: List[Optional[U]] = [None] * len(items)
        for future in as_completed(future_to_idx):
            idx = future_to_idx[future]
            try:
                results[idx] = future.result()
            except Exception as exc:
                raise TransformationError(f"Error processing item {idx}: {exc}") from exc

    return results  # type: ignore[return-value]


async def parallel_async(
    data: Iterable[T],
    async_transform_fn: AsyncTransformerFn[T, U],
    concurrency: int = 4,
) -> List[U]:
    """Transform items concurrently using ``asyncio`` with semaphore control.

    Args:
        data: Items to process.
        async_transform_fn: Async function applied to each item.
        concurrency: Max concurrent tasks.

    Returns:
        Transformed results in original order.
    """
    if concurrency <= 0:
        # Zero would wait for ever: nothing is ever allowed to start.
        raise ValueError("Concurrency must be positive")
    items = list(data)
    if not items:
        return []
    sem = asyncio.Semaphore(concurrency)

    async def _bounded(item: T, idx: int) -> Tuple[int, U]:
        async with sem:
            out = async_transform_fn(item)
            # A plain function is accepted too: only async work is waited for.
            if inspect.isawaitable(out):
                out = await out
            return idx, out

    tasks = [_bounded(item, i) for i, item in enumerate(items)]
    raw = await asyncio.gather(*tasks, return_exceptions=True)

    results: List[Optional[U]] = [None] * len(items)
    for entry in raw:
        if isinstance(entry, BaseException):
            raise TransformationError(f"Async transformation failed: {entry}") from entry
        idx, val = entry
        results[idx] = val

    return results  # type: ignore[return-value]


def map_transformer(
    transformer_fn: TransformerFn[T, U],
    compose_fn: TransformerFn[U, V],
) -> TransformerFn[T, V]:
    """Compose two transformer functions into one.

    Example:
        >>> combined = map_transformer(json.loads, lambda d: d['name'].upper())
        >>> combined('{"name":"alice"}')
        'ALICE'
    """
    def _composed(input_data: T) -> V:
        return compose_fn(transformer_fn(input_data))
    return _composed


def batch_parallel(
    data: Iterable[T],
    batch_size: int,
    batch_fn: BatchFn[T, U],
    concurrency: int = 4,
    use_processes: bool = False,
) -> List[U]:
    """Batch data then process batches in parallel.

    Args:
        data: Items to process.
        batch_size: Size of each batch.
        batch_fn: Processes a batch.
        concurrency: Number of batches to process concurrently.
        use_processes: Use processes instead of threads.
    """
    if batch_size <= 0:
        raise ValueError("Batch size must be positive")
    items = list(data)
    if not items:
        return []
    batches = [items[i:i + batch_size] for i in range(0, len(items), batch_size)]

    def _process(chunk: List[T]) -> List[U]:
        r = batch_fn(chunk)
        return r if isinstance(r, list) else [r]

    batch_results = parallel(batches, _process, concurrency, use_processes)

    final: List[U] = []
    for br in batch_results:
        if isinstance(br, list):
            final.extend(br)
        else:
            final.append(br)
    return final


# ── ChainableTransformer ────────────────────────────────────────────────

_NO_INITIAL: Any = object()


class ChainableTransformer:
    """Fluent chainable transformer with lazy evaluation.

    Example::

        result = (ChainableTransformer([1, 2, 3, 4])
            .map(lambda x: x * 2)
            .filter(lambda x: x > 4)
            .to_list())
        # [6, 8]
    """

    __slots__ = ('_data', '_transformations')

    def __init__(self, data: Iterable) -> None:
        # Something that can be read only once (an iterator, a generator) is read now and
        # kept, so that two transformers built from one start do not eat each other's data.
        self._data = list(data) if iter(data) is data else data
        self._transformations: List[Callable] = []

    def _clone(self, extra: Callable) -> ChainableTransformer:
        ct = ChainableTransformer(self._data)
        ct._transformations = [*self._transformations, extra]
        return ct

    def map(self, fn: Callable) -> ChainableTransformer:
        """Apply *fn* to each element (lazy)."""
        _map = builtins_map
        return self._clone(lambda it, _fn=fn: _map(_fn, it))

    def filter(self, predicate: Callable) -> ChainableTransformer:
        """Keep elements matching *predicate* (lazy)."""
        _filter = builtins_filter
        return self._clone(lambda it, _p=predicate: _filter(_p, it))

    def tap(self, look: Callable) -> ChainableTransformer:
        """A step that only looks. When the transformer runs, *look* is called once with
        a list of the items as they are at this place in the row. The list is a copy:
        whatever *look* does to it or returns, the same items flow on."""
        def _tap(it: Iterable) -> list:
            items = list(it)
            look(list(items))
            return items
        return self._clone(_tap)

    def batch(self, size: int) -> ChainableTransformer:
        """Group elements into batches of *size*."""
        if size <= 0:
            raise ValueError("Batch size must be positive")

        def _batch(it: Iterable) -> Iterator:
            lst = list(it)
            for i in range(0, len(lst), size):
                yield lst[i:i + size]
        return self._clone(_batch)

    def parallel(self, transform_fn: Callable, concurrency: int = 4) -> ChainableTransformer:
        """Apply *transform_fn* concurrently."""
        def _par(it: Iterable) -> list:
            return parallel(list(it), transform_fn, concurrency)
        return self._clone(_par)

    def to_list(self) -> List[Any]:
        """Execute all transformations and materialise as a list."""
        result: Any = self._data
        for t in self._transformations:
            result = t(result)
        return list(result)

    def to_iterator(self) -> Iterator[Any]:
        """Execute all transformations and return an iterator."""
        result: Any = self._data
        for t in self._transformations:
            result = t(result)
        return iter(result)

    def reduce(self, fn: Callable, initial: Any = _NO_INITIAL) -> Any:
        """Reduce the transformed data to a single value. A starting value of ``None``
        given on purpose is a starting value."""
        it = self.to_iterator()
        if initial is not _NO_INITIAL:
            return reduce(fn, it, initial)
        return reduce(fn, it)


# Grab builtins without shadowing
import builtins as _builtins
builtins_map = _builtins.map
builtins_filter = _builtins.filter


# ── Utility wrappers ─────────────────────────────────────────────────────

def safe_transform(
    transform_fn: TransformerFn[T, U],
    default: U = None,  # type: ignore[assignment]
) -> TransformerFn[T, Union[U, Any]]:
    """Wrap *transform_fn* to return *default* on exception.

    Example:
        >>> safe_int = safe_transform(int, 0)
        >>> safe_int("abc")
        0
    """
    def _wrapper(input_data: T) -> Union[U, Any]:
        try:
            return transform_fn(input_data)
        except Exception:
            return default
    return _wrapper


def null_safe_transform(
    transform_fn: TransformerFn[T, U],
) -> TransformerFn[Optional[T], Optional[U]]:
    """Wrap *transform_fn* to pass through ``None`` unchanged."""
    def _wrapper(input_data: Optional[T]) -> Optional[U]:
        return None if input_data is None else transform_fn(input_data)
    return _wrapper


def chainable(data: Iterable[T]) -> ChainableTransformer:
    """Create a ``ChainableTransformer`` for fluent API usage."""
    return ChainableTransformer(data)


# Alias
map_ = map_transformer

__all__ = [
    'TransformerFn', 'AsyncTransformerFn', 'BatchFn', 'AsyncBatchFn',
    'TransformationError',
    'transform', 'pipe', 'batch', 'parallel', 'parallel_async',
    'map_transformer', 'batch_parallel',
    'ChainableTransformer', 'chainable',
    'safe_transform', 'null_safe_transform',
    'map_',
]
