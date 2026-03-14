"""
iterator — Generic Iteration Protocol

Unified interface for iterating over any collection or sequence,
enabling composable iteration patterns with lazy evaluation.

Protocol:
    Iterator has: has_next() → bool, next() → T, reset() → void

All transformation operations (map, filter, take, drop) are lazy —
they return new iterators that produce values on demand.

List materialization:
    ``SequenceIterator.__init__`` calls ``list(collection)`` to support
    ``reset()`` and ``has_next()`` via random access.  This means generators
    and other single-pass iterables are **fully materialized into memory** on
    construction.  For very large or infinite sources, use ``Stream`` instead.
"""

from __future__ import annotations

from typing import Callable, Generic, TypeVar, Iterator as PyIterator, Iterable, List, Any
from abc import ABC, abstractmethod

T = TypeVar("T")
U = TypeVar("U")
R = TypeVar("R")


class IteratorProtocol(ABC, Generic[T]):
    """
    Abstract base for all iterators in this module.

    All concrete iterators implement has_next(), next(), and reset().
    """

    @abstractmethod
    def has_next(self) -> bool:
        """Check if more elements exist."""
        ...

    @abstractmethod
    def next(self) -> T:
        """
        Get next element.

        Raises:
            StopIteration: If the iterator is exhausted
        """
        ...

    @abstractmethod
    def reset(self) -> None:
        """Return iterator to start."""
        ...

    # Chainable transformation methods (convenience on the class)
    def map(self, fn: Callable[[T], U]) -> "MappedIterator[T, U]":
        """Create lazy mapped iterator."""
        return MappedIterator(self, fn)

    def filter(self, predicate: Callable[[T], bool]) -> "FilteredIterator[T]":
        """Create lazy filtered iterator."""
        return FilteredIterator(self, predicate)

    def take(self, n: int) -> "TakenIterator[T]":
        """Create iterator yielding first n elements."""
        return TakenIterator(self, n)

    def drop(self, n: int) -> "DroppedIterator[T]":
        """Create iterator skipping first n elements."""
        return DroppedIterator(self, n)

    def fold(self, initial: R, fn: Callable[[R, T], R]) -> R:
        """Consume iterator and reduce to value."""
        return fold(self, initial, fn)

    def to_list(self) -> List[T]:
        """Consume iterator into a Python list."""
        return to_list(self)

    # Python protocol integration
    def __iter__(self) -> PyIterator[T]:
        return self

    def __next__(self) -> T:
        if not self.has_next():
            raise StopIteration
        return self.next()


class SequenceIterator(IteratorProtocol[T]):
    """
    Iterator over a sequence (list, tuple, string, or any indexable).

    Stores the original collection for reset() support.
    """

    def __init__(self, collection: Iterable[T]) -> None:
        self._items: List[T] = list(collection)
        self._index: int = 0

    def has_next(self) -> bool:
        return self._index < len(self._items)

    def next(self) -> T:
        if not self.has_next():
            raise StopIteration("Iterator is exhausted")
        item = self._items[self._index]
        self._index += 1
        return item

    def reset(self) -> None:
        self._index = 0

    def __repr__(self) -> str:
        return f"SequenceIterator(pos={self._index}/{len(self._items)})"


class MappedIterator(IteratorProtocol[U], Generic[T, U]):
    """Lazy iterator that applies a function to each element."""

    def __init__(self, source: IteratorProtocol[T], fn: Callable[[T], U]) -> None:
        self._source = source
        self._fn = fn

    def has_next(self) -> bool:
        return self._source.has_next()

    def next(self) -> U:
        return self._fn(self._source.next())

    def reset(self) -> None:
        self._source.reset()

    def __repr__(self) -> str:
        return f"MappedIterator({self._source!r})"


class FilteredIterator(IteratorProtocol[T]):
    """
    Lazy iterator that skips elements not matching a predicate.

    Needs to peek ahead to know if there's a next matching element.
    """

    def __init__(self, source: IteratorProtocol[T], predicate: Callable[[T], bool]) -> None:
        self._source = source
        self._predicate = predicate
        self._next_item: Any = _SENTINEL
        self._advance()

    def _advance(self) -> None:
        """Find the next matching element or mark as exhausted."""
        self._next_item = _SENTINEL
        while self._source.has_next():
            item = self._source.next()
            if self._predicate(item):
                self._next_item = item
                return

    def has_next(self) -> bool:
        return self._next_item is not _SENTINEL

    def next(self) -> T:
        if not self.has_next():
            raise StopIteration("FilteredIterator is exhausted")
        item = self._next_item
        self._advance()
        return item

    def reset(self) -> None:
        self._source.reset()
        self._next_item = _SENTINEL
        self._advance()

    def __repr__(self) -> str:
        return f"FilteredIterator({self._source!r})"


class TakenIterator(IteratorProtocol[T]):
    """Lazy iterator that yields at most n elements."""

    def __init__(self, source: IteratorProtocol[T], n: int) -> None:
        self._source = source
        self._n = max(0, n)
        self._count = 0

    def has_next(self) -> bool:
        return self._count < self._n and self._source.has_next()

    def next(self) -> T:
        if not self.has_next():
            raise StopIteration("TakenIterator is exhausted")
        self._count += 1
        return self._source.next()

    def reset(self) -> None:
        self._source.reset()
        self._count = 0

    def __repr__(self) -> str:
        return f"TakenIterator(n={self._n}, pos={self._count}, {self._source!r})"


class DroppedIterator(IteratorProtocol[T]):
    """Lazy iterator that skips first n elements."""

    def __init__(self, source: IteratorProtocol[T], n: int) -> None:
        self._source = source
        self._n = max(0, n)
        self._dropped = False

    def _drop_prefix(self) -> None:
        """Skip the first n elements on first access."""
        if not self._dropped:
            for _ in range(self._n):
                if self._source.has_next():
                    self._source.next()
            self._dropped = True

    def has_next(self) -> bool:
        self._drop_prefix()
        return self._source.has_next()

    def next(self) -> T:
        self._drop_prefix()
        if not self._source.has_next():
            raise StopIteration("DroppedIterator is exhausted")
        return self._source.next()

    def reset(self) -> None:
        self._source.reset()
        self._dropped = False

    def __repr__(self) -> str:
        return f"DroppedIterator(n={self._n}, {self._source!r})"


class _Sentinel:
    """Sentinel value to distinguish missing items from None."""
    def __repr__(self) -> str:
        return "<SENTINEL>"


_SENTINEL = _Sentinel()


# ---------------------------------------------------------------------------
# Module-level functional API
# ---------------------------------------------------------------------------

def iterator(collection: Iterable[T]) -> SequenceIterator[T]:
    """
    Create iterator from array, list, string, or any iterable.

    Args:
        collection: Any iterable (list, tuple, string, generator)

    Returns:
        SequenceIterator over the collection

    Example:
        >>> it = iterator([1, 2, 3])
        >>> it.has_next()
        True
        >>> it.next()
        1
    """
    return SequenceIterator(collection)


def has_next(it: IteratorProtocol) -> bool:
    """
    Check if more elements exist.

    Args:
        it: An iterator

    Returns:
        True if there are more elements, False if exhausted
    """
    return it.has_next()


def next_item(it: IteratorProtocol[T]) -> T:
    """
    Get next element or raise if exhausted.

    Args:
        it: An iterator

    Returns:
        The next element

    Raises:
        StopIteration: If the iterator is exhausted
    """
    return it.next()


def reset(it: IteratorProtocol) -> None:
    """
    Return iterator to start.

    Args:
        it: An iterator
    """
    it.reset()


def map(it: IteratorProtocol[T], fn: Callable[[T], U]) -> MappedIterator[T, U]:
    """
    Create lazy iterator that applies function to each element.

    Args:
        it: Source iterator
        fn: Function to apply to each element

    Returns:
        MappedIterator (lazy, no evaluation until next() is called)

    Example:
        >>> it = map(iterator([1, 2, 3]), lambda x: x * 2)
        >>> to_list(it)
        [2, 4, 6]
    """
    return MappedIterator(it, fn)


def filter(it: IteratorProtocol[T], predicate: Callable[[T], bool]) -> FilteredIterator[T]:
    """
    Create lazy iterator that skips non-matching elements.

    Args:
        it: Source iterator
        predicate: Test function for each element

    Returns:
        FilteredIterator (lazy evaluation)

    Example:
        >>> it = filter(iterator([1, 2, 3, 4]), lambda x: x > 2)
        >>> to_list(it)
        [3, 4]
    """
    return FilteredIterator(it, predicate)


def take(it: IteratorProtocol[T], n: int) -> TakenIterator[T]:
    """
    Create lazy iterator that yields first n elements.

    Args:
        it: Source iterator
        n: Maximum number of elements to yield

    Returns:
        TakenIterator (lazy evaluation)

    Example:
        >>> it = take(iterator([1, 2, 3, 4]), 2)
        >>> to_list(it)
        [1, 2]
    """
    return TakenIterator(it, n)


def drop(it: IteratorProtocol[T], n: int) -> DroppedIterator[T]:
    """
    Create lazy iterator that skips first n elements.

    Args:
        it: Source iterator
        n: Number of elements to skip

    Returns:
        DroppedIterator (lazy evaluation)

    Example:
        >>> it = drop(iterator([1, 2, 3, 4]), 2)
        >>> to_list(it)
        [3, 4]
    """
    return DroppedIterator(it, n)


def fold(it: IteratorProtocol[T], initial: R, fn: Callable[[R, T], R]) -> R:
    """
    Consume iterator and reduce to single value.

    Args:
        it: Source iterator (will be fully consumed)
        initial: Starting accumulator value
        fn: Function (accumulator, element) -> new accumulator

    Returns:
        Final accumulated value

    Example:
        >>> fold(iterator([1, 2, 3]), 0, lambda acc, x: acc + x)
        6
    """
    acc = initial
    while it.has_next():
        acc = fn(acc, it.next())
    return acc


def to_list(it: IteratorProtocol[T]) -> List[T]:
    """
    Consume iterator into Python list.

    Args:
        it: Source iterator (will be fully consumed)

    Returns:
        Python list with all remaining elements

    Example:
        >>> to_list(iterator([1, 2, 3]))
        [1, 2, 3]
    """
    result = []
    while it.has_next():
        result.append(it.next())
    return result


__all__ = [
    "IteratorProtocol",
    "SequenceIterator",
    "MappedIterator",
    "FilteredIterator",
    "TakenIterator",
    "DroppedIterator",
    "iterator",
    "has_next",
    "next_item",
    "reset",
    "map",
    "filter",
    "take",
    "drop",
    "fold",
    "to_list",
]
