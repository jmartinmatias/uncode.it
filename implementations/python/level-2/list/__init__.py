"""
list — Functional Linked List

Immutable singly-linked list with structural sharing for memory-efficient
operations and predictable functional composition.

Structure: ``list<T> = Nil | Cons(head: T, tail: list<T>)``

Structural sharing: ``cons`` is O(1); ``tail`` reuses existing structure.

Iterative implementations:
    ``map``, ``filter``, ``append``, and ``flat_map`` use an iterative
    collect-then-build approach to avoid stack overflow on large lists.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Generic, Iterator, Optional, TypeVar

T = TypeVar("T")
U = TypeVar("U")
R = TypeVar("R")


# ── Core types ───────────────────────────────────────────────────────────

class FList(Generic[T]):
    """Base class for functional linked list nodes."""
    __slots__ = ()


@dataclass(frozen=True, slots=True)
class Nil(FList):
    """Represents an empty list."""

    def __repr__(self) -> str:
        return "Nil"

    def __len__(self) -> int:
        return 0


@dataclass(frozen=True, slots=True, eq=False)
class Cons(FList, Generic[T]):
    """A list node: ``head`` element paired with a ``tail`` list."""
    head: T
    tail: FList

    def __repr__(self) -> str:
        parts: list[str] = []
        node: FList = self
        while isinstance(node, Cons):
            parts.append(repr(node.head))
            node = node.tail
        return f"[{', '.join(parts)}]"

    def __len__(self) -> int:
        return length(self)

    def __eq__(self, other: object) -> bool:
        # Walked in a loop, not by the list calling itself: a list of 20,000 elements
        # must not run out of stack when it is compared.
        if not isinstance(other, Cons):
            return NotImplemented
        a, b = self, other
        while isinstance(a, Cons) and isinstance(b, Cons):
            if a is b:
                return True
            if not _same_element(a.head, b.head):
                return False
            a, b = a.tail, b.tail
        return isinstance(a, Nil) and isinstance(b, Nil)

    def __hash__(self) -> int:
        heads = []
        node: FList = self
        while isinstance(node, Cons):
            heads.append(node.head)
            node = node.tail
        return hash(tuple(heads))


def _same_element(a: Any, b: Any) -> bool:
    """The default "is equal" for elements: equal, or both NaN (so a list equals itself)."""
    return a is b or a == b or (a != a and b != b)


def _whole_count(n: Any) -> int:
    """A count of elements: a whole number, zero or more. 2.5 counts as 2; a negative
    number, or something that is no number, as 0."""
    if isinstance(n, bool) or not isinstance(n, (int, float)) or n != n or n <= 0:
        return 0
    return 2 ** 63 if n == float("inf") else int(n)


List = FList
NIL = Nil()


# ── Constructors ─────────────────────────────────────────────────────────

def nil() -> Nil:
    """Create an empty list.

    Example:
        >>> nil()
        Nil
    """
    return NIL


def cons(head: T, tail: FList) -> Cons[T]:
    """Prepend *head* to *tail* (O(1), structural sharing).

    Example:
        >>> cons(1, cons(2, nil()))
        [1, 2]
    """
    return Cons(head, tail)


# ── Predicates / accessors ───────────────────────────────────────────────

def is_empty(lst: FList) -> bool:
    """Return ``True`` if *lst* is ``Nil``.

    Example:
        >>> is_empty(nil())
        True
    """
    return isinstance(lst, Nil)


def head(lst: FList[T]) -> T:
    """Return the first element.

    Raises:
        ValueError: If the list is empty.
    """
    if isinstance(lst, Cons):
        return lst.head
    raise ValueError("head called on empty list")


def tail(lst: FList[T]) -> FList[T]:
    """Return everything after the first element (O(1), structural sharing).

    Raises:
        ValueError: If the list is empty.
    """
    if isinstance(lst, Cons):
        return lst.tail
    raise ValueError("tail called on empty list")


def length(lst: FList) -> int:
    """Count the number of elements (O(n))."""
    count = 0
    node = lst
    while isinstance(node, Cons):
        count += 1
        node = node.tail
    return count


# ── Operations ───────────────────────────────────────────────────────────

def append(lst1: FList[T], lst2: FList[T]) -> FList[T]:
    """Concatenate two lists. Structurally shares *lst2*.

    Example:
        >>> append(from_python([1, 2]), from_python([3, 4]))
        [1, 2, 3, 4]
    """
    # Collect lst1 elements, then build from right
    elements: list[T] = []
    node = lst1
    while isinstance(node, Cons):
        elements.append(node.head)
        node = node.tail
    result: FList[T] = lst2
    for elem in reversed(elements):
        result = Cons(elem, result)
    return result


def reverse(lst: FList[T]) -> FList[T]:
    """Reverse list order (O(n)).

    Example:
        >>> reverse(from_python([1, 2, 3]))
        [3, 2, 1]
    """
    acc: FList[T] = NIL
    node = lst
    while isinstance(node, Cons):
        acc = Cons(node.head, acc)
        node = node.tail
    return acc


def map(lst: FList[T], fn: Callable[[T], U]) -> FList[U]:
    """Apply *fn* to each element, returning a new list.

    Example:
        >>> map(from_python([1, 2, 3]), lambda x: x * 2)
        [2, 4, 6]
    """
    collected: list[U] = []
    node = lst
    while isinstance(node, Cons):
        collected.append(fn(node.head))
        node = node.tail
    result: FList[U] = NIL
    for elem in reversed(collected):
        result = Cons(elem, result)
    return result


def filter(lst: FList[T], predicate: Callable[[T], bool]) -> FList[T]:
    """Keep elements matching *predicate*.

    Example:
        >>> filter(from_python([1, 2, 3, 4]), lambda x: x > 2)
        [3, 4]
    """
    matching: list[T] = []
    node = lst
    while isinstance(node, Cons):
        if predicate(node.head):
            matching.append(node.head)
        node = node.tail
    result: FList[T] = NIL
    for elem in reversed(matching):
        result = Cons(elem, result)
    return result


def fold(lst: FList[T], initial: R, fn: Callable[[R, T], R]) -> R:
    """Left-associative fold (reduce).

    Example:
        >>> fold(from_python([1, 2, 3]), 0, lambda acc, x: acc + x)
        6
    """
    acc = initial
    node = lst
    while isinstance(node, Cons):
        acc = fn(acc, node.head)
        node = node.tail
    return acc


def equals(
    lst1: FList,
    lst2: FList,
    eq_fn: Optional[Callable[[Any, Any], bool]] = None,
) -> bool:
    """Compare two lists for structural equality.

    Args:
        lst1: First list.
        lst2: Second list.
        eq_fn: Custom element comparison (defaults to ``==``).
    """
    compare = eq_fn or _same_element
    n1, n2 = lst1, lst2
    while isinstance(n1, Cons) and isinstance(n2, Cons):
        if not compare(n1.head, n2.head):
            return False
        n1, n2 = n1.tail, n2.tail
    return isinstance(n1, Nil) and isinstance(n2, Nil)


# ── Conversion ───────────────────────────────────────────────────────────

def from_python(iterable) -> FList:
    """Create a functional list from any Python iterable.

    Example:
        >>> from_python([1, 2, 3])
        [1, 2, 3]
    """
    items = list(iterable)
    result: FList = NIL
    for item in reversed(items):
        result = Cons(item, result)
    return result


def to_python(lst: FList[T]) -> list:
    """Convert a functional list to a Python list.

    Example:
        >>> to_python(from_python([1, 2, 3]))
        [1, 2, 3]
    """
    result: list[T] = []
    node = lst
    while isinstance(node, Cons):
        result.append(node.head)
        node = node.tail
    return result


# ── Extra operations ─────────────────────────────────────────────────────

def take(lst: FList[T], n: int) -> FList[T]:
    """Return a new list with the first *n* elements.

    Example:
        >>> take(from_python([1, 2, 3, 4]), 2)
        [1, 2]
    """
    n = _whole_count(n)
    collected: list[T] = []
    node = lst
    while n > 0 and isinstance(node, Cons):
        collected.append(node.head)
        node = node.tail
        n -= 1
    result: FList[T] = NIL
    for elem in reversed(collected):
        result = Cons(elem, result)
    return result


def drop(lst: FList[T], n: int) -> FList[T]:
    """Skip the first *n* elements (O(n), structural sharing for tail).

    Example:
        >>> drop(from_python([1, 2, 3, 4]), 2)
        [3, 4]
    """
    node = lst
    remaining = _whole_count(n)
    while remaining > 0 and isinstance(node, Cons):
        node = node.tail
        remaining -= 1
    return node


def flat_map(lst: FList[T], fn: Callable[[T], FList[U]]) -> FList[U]:
    """Apply *fn* to each element, flatten the resulting lists.

    Example:
        >>> flat_map(from_python([1, 2]), lambda x: from_python([x, x * 10]))
        [1, 10, 2, 20]
    """
    segments: list[FList[U]] = []
    node = lst
    while isinstance(node, Cons):
        segments.append(fn(node.head))
        node = node.tail
    result: FList[U] = NIL
    for seg in reversed(segments):
        result = append(seg, result)
    return result


__all__ = [
    "FList",
    "Nil",
    "Cons",
    "List",
    "NIL",
    "nil",
    "cons",
    "is_empty",
    "head",
    "tail",
    "length",
    "append",
    "reverse",
    "map",
    "filter",
    "fold",
    "equals",
    "from_python",
    "to_python",
    "take",
    "drop",
    "flat_map",
]
