"""
iterator — Generic Iteration Protocol

Unified interface for iterating over any collection or sequence,
enabling composable iteration patterns with lazy evaluation.

Protocol:
    Iterator has: ``has_next() -> bool``, ``next() -> T``, ``reset() -> None``

All transformation operations (``map``, ``filter``, ``take``, ``drop``) are
lazy — they return new iterators that produce values on demand.

List materialisation:
    ``SequenceIterator.__init__`` calls ``list(collection)`` to support
    ``reset()`` and ``has_next()`` via random access.  For very large or
    infinite sources, use ``Stream`` instead.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Callable, Generic, Iterable, Iterator as PyIterator, List, TypeVar

T = TypeVar("T")
U = TypeVar("U")
R = TypeVar("R")


class _Sentinel:
    """Sentinel value to distinguish missing items from ``None``."""
    __slots__ = ()

    def __repr__(self) -> str:
        return "<SENTINEL>"


_SENTINEL = _Sentinel()


# ── Abstract protocol ────────────────────────────────────────────────────

class IteratorExhausted(LookupError):
    """``next()`` was called on an iterator with nothing left.

    Deliberately not a ``StopIteration``: Python's own loops, ``list(...)`` and
    generators swallow that one without a word, so asking too often inside them
    used to give fewer elements and no error.
    """


def _whole_count(n: object) -> int:
    """A count of elements: a whole number, zero or more. 2.5 counts as 2; a negative
    number, or something that is no number, as 0."""
    if isinstance(n, bool) or not isinstance(n, (int, float)) or n != n or n <= 0:
        return 0
    if n == float("inf"):
        return 2 ** 63
    return int(n)


class IteratorProtocol(ABC, Generic[T]):
    """Abstract base for all iterators in this module."""

    __slots__ = ()

    @abstractmethod
    def has_next(self) -> bool:
        """Return ``True`` if more elements exist."""

    @abstractmethod
    def next(self) -> T:
        """Return the next element.

        Raises:
            IteratorExhausted: If the iterator is exhausted.
        """

    @abstractmethod
    def reset(self) -> None:
        """Return the iterator to its starting position."""

    # Chainable convenience methods
    def map(self, fn: Callable[[T], U]) -> MappedIterator[T, U]:
        """Create a lazy mapped iterator."""
        return MappedIterator(self, fn)

    def filter(self, predicate: Callable[[T], bool]) -> FilteredIterator[T]:
        """Create a lazy filtered iterator."""
        return FilteredIterator(self, predicate)

    def take(self, n: int) -> TakenIterator[T]:
        """Create an iterator yielding at most *n* elements."""
        return TakenIterator(self, n)

    def drop(self, n: int) -> DroppedIterator[T]:
        """Create an iterator skipping the first *n* elements."""
        return DroppedIterator(self, n)

    def fold(self, initial: R, fn: Callable[[R, T], R]) -> R:
        """Consume the iterator and reduce to a single value."""
        return fold(self, initial, fn)

    def to_list(self) -> List[T]:
        """Consume the iterator into a Python list."""
        return to_list(self)

    # Python iterator protocol integration
    def __iter__(self) -> PyIterator[T]:
        return self

    def __next__(self) -> T:
        if not self.has_next():
            raise StopIteration
        return self.next()


# ── Concrete iterators ───────────────────────────────────────────────────

class SequenceIterator(IteratorProtocol[T]):
    """Iterator backed by an indexable list."""

    __slots__ = ('_items', '_index')

    def __init__(self, collection: Iterable[T]) -> None:
        self._items: List[T] = list(collection)
        self._index: int = 0

    def has_next(self) -> bool:
        return self._index < len(self._items)

    def next(self) -> T:
        if self._index >= len(self._items):
            raise IteratorExhausted("Iterator is exhausted")
        item = self._items[self._index]
        self._index += 1
        return item

    def reset(self) -> None:
        self._index = 0

    def __repr__(self) -> str:
        return f"SequenceIterator(pos={self._index}/{len(self._items)})"


class MappedIterator(IteratorProtocol[U], Generic[T, U]):
    """Lazy iterator applying *fn* to each element."""

    __slots__ = ('_source', '_fn')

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
    """Lazy iterator that skips elements not matching *predicate*.

    Peeks ahead so ``has_next`` can be answered without consuming.
    """

    __slots__ = ('_source', '_predicate', '_next_item', '_primed')

    def __init__(self, source: IteratorProtocol[T], predicate: Callable[[T], bool]) -> None:
        self._source = source
        self._predicate = predicate
        self._next_item = _SENTINEL
        # Lazy: the source is not read and the predicate not called until the first question.
        self._primed = False

    def _advance(self) -> None:
        self._next_item = _SENTINEL
        while self._source.has_next():
            item = self._source.next()
            if self._predicate(item):
                self._next_item = item
                return

    def _prime(self) -> None:
        if not self._primed:
            self._primed = True
            self._advance()

    def has_next(self) -> bool:
        self._prime()
        return self._next_item is not _SENTINEL

    def next(self) -> T:
        self._prime()
        if self._next_item is _SENTINEL:
            raise IteratorExhausted("FilteredIterator is exhausted")
        item = self._next_item
        # Look for the following match only when it is asked for.
        self._next_item = _SENTINEL
        self._primed = False
        return item  # type: ignore[return-value]

    def reset(self) -> None:
        self._source.reset()
        self._next_item = _SENTINEL
        self._primed = False

    def __repr__(self) -> str:
        return f"FilteredIterator({self._source!r})"


class TakenIterator(IteratorProtocol[T]):
    """Lazy iterator yielding at most *n* elements."""

    __slots__ = ('_source', '_n', '_count')

    def __init__(self, source: IteratorProtocol[T], n: int) -> None:
        self._source = source
        self._n = _whole_count(n)
        self._count = 0

    def has_next(self) -> bool:
        return self._count < self._n and self._source.has_next()

    def next(self) -> T:
        if not self.has_next():
            raise IteratorExhausted("TakenIterator is exhausted")
        self._count += 1
        return self._source.next()

    def reset(self) -> None:
        self._source.reset()
        self._count = 0

    def __repr__(self) -> str:
        return f"TakenIterator(n={self._n}, pos={self._count}, {self._source!r})"


class DroppedIterator(IteratorProtocol[T]):
    """Lazy iterator that skips the first *n* elements."""

    __slots__ = ('_source', '_n', '_dropped')

    def __init__(self, source: IteratorProtocol[T], n: int) -> None:
        self._source = source
        self._n = _whole_count(n)
        self._dropped = False

    def _ensure_dropped(self) -> None:
        if not self._dropped:
            for _ in range(self._n):
                if not self._source.has_next():
                    break
                self._source.next()
            self._dropped = True

    def has_next(self) -> bool:
        self._ensure_dropped()
        return self._source.has_next()

    def next(self) -> T:
        self._ensure_dropped()
        if not self._source.has_next():
            raise IteratorExhausted("DroppedIterator is exhausted")
        return self._source.next()

    def reset(self) -> None:
        self._source.reset()
        self._dropped = False

    def __repr__(self) -> str:
        return f"DroppedIterator(n={self._n}, {self._source!r})"


# ── Module-level functional API ──────────────────────────────────────────

def iterator(collection: Iterable[T]) -> SequenceIterator[T]:
    """Create an iterator from any iterable.

    Args:
        collection: Any iterable (list, tuple, string, generator).

    Returns:
        ``SequenceIterator`` over the collection.

    Example:
        >>> it = iterator([1, 2, 3])
        >>> it.next()
        1
    """
    return SequenceIterator(collection)


def has_next(it: IteratorProtocol) -> bool:
    """Check if more elements exist."""
    return it.has_next()


def next_item(it: IteratorProtocol[T]) -> T:
    """Get the next element (raises ``IteratorExhausted`` when exhausted)."""
    return it.next()


def reset(it: IteratorProtocol) -> None:
    """Return the iterator to its starting position."""
    it.reset()


def map(it: IteratorProtocol[T], fn: Callable[[T], U]) -> MappedIterator[T, U]:
    """Create a lazy mapped iterator.

    Example:
        >>> to_list(map(iterator([1, 2, 3]), lambda x: x * 2))
        [2, 4, 6]
    """
    return MappedIterator(it, fn)


def filter(it: IteratorProtocol[T], predicate: Callable[[T], bool]) -> FilteredIterator[T]:
    """Create a lazy filtered iterator.

    Example:
        >>> to_list(filter(iterator([1, 2, 3, 4]), lambda x: x > 2))
        [3, 4]
    """
    return FilteredIterator(it, predicate)


def take(it: IteratorProtocol[T], n: int) -> TakenIterator[T]:
    """Create a lazy iterator yielding the first *n* elements."""
    return TakenIterator(it, n)


def drop(it: IteratorProtocol[T], n: int) -> DroppedIterator[T]:
    """Create a lazy iterator skipping the first *n* elements."""
    return DroppedIterator(it, n)


def fold(it: IteratorProtocol[T], initial: R, fn: Callable[[R, T], R]) -> R:
    """Consume the iterator and reduce to a single value.

    Example:
        >>> fold(iterator([1, 2, 3]), 0, lambda acc, x: acc + x)
        6
    """
    acc = initial
    while it.has_next():
        acc = fn(acc, it.next())
    return acc


def to_list(it: IteratorProtocol[T]) -> List[T]:
    """Consume the iterator into a Python list.

    Example:
        >>> to_list(iterator([1, 2, 3]))
        [1, 2, 3]
    """
    result: List[T] = []
    while it.has_next():
        result.append(it.next())
    return result


__all__ = [
    "IteratorExhausted",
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
