"""
list — Functional Linked List

Immutable singly-linked list with structural sharing for memory-efficient
operations and predictable functional composition.

Structure: list<T> = Nil | Cons(head: T, tail: list<T>)

Structural sharing: prepend/cons is O(1), tail reuses existing structure.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Generic, TypeVar, Optional, Iterator, Any
from functools import reduce as _reduce

T = TypeVar("T")
U = TypeVar("U")
R = TypeVar("R")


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


@dataclass(frozen=True, slots=True)
class Cons(FList, Generic[T]):
    """Represents a list node with a head element and tail list."""
    head: T
    tail: FList

    def __repr__(self) -> str:
        elements = []
        node: FList = self
        while isinstance(node, Cons):
            elements.append(repr(node.head))
            node = node.tail
        return f"[{', '.join(elements)}]"

    def __len__(self) -> int:
        return length(self)


# The List type alias
List = FList

# Singleton for Nil
NIL = Nil()


def nil() -> Nil:
    """
    Create empty list.

    Returns:
        Nil (empty list)

    Example:
        >>> nil()
        Nil
    """
    return NIL


def cons(head: T, tail: FList) -> Cons[T]:
    """
    Prepend element to list (O(1), structural sharing).

    Args:
        head: The element to prepend
        tail: The existing list

    Returns:
        New Cons node with head prepended to tail

    Example:
        >>> cons(1, cons(2, nil()))
        [1, 2]
    """
    return Cons(head, tail)


def is_empty(lst: FList) -> bool:
    """
    Check if list is empty.

    Args:
        lst: A functional list

    Returns:
        True if Nil, False if Cons

    Example:
        >>> is_empty(nil())
        True
        >>> is_empty(cons(1, nil()))
        False
    """
    return isinstance(lst, Nil)


def head(lst: FList[T]) -> T:
    """
    Get first element or raise if empty.

    Args:
        lst: A non-empty functional list

    Returns:
        The head element

    Raises:
        ValueError: If the list is empty

    Example:
        >>> head(cons(1, cons(2, nil())))
        1
    """
    match lst:
        case Cons(head=h):
            return h
        case Nil():
            raise ValueError("head called on empty list")


def tail(lst: FList[T]) -> FList[T]:
    """
    Get all elements except first, or raise if empty.

    Args:
        lst: A non-empty functional list

    Returns:
        The tail list (structural sharing, O(1))

    Raises:
        ValueError: If the list is empty

    Example:
        >>> tail(cons(1, cons(2, cons(3, nil()))))
        [2, 3]
    """
    match lst:
        case Cons(tail=t):
            return t
        case Nil():
            raise ValueError("tail called on empty list")


def length(lst: FList) -> int:
    """
    Get number of elements.

    Args:
        lst: A functional list

    Returns:
        The number of elements

    Example:
        >>> length(cons(1, cons(2, cons(3, nil()))))
        3
        >>> length(nil())
        0
    """
    count = 0
    node = lst
    while isinstance(node, Cons):
        count += 1
        node = node.tail
    return count


def append(lst1: FList[T], lst2: FList[T]) -> FList[T]:
    """
    Concatenate two lists.

    Structurally shares lst2 (appended to tail of lst1 copy).

    Args:
        lst1: First list
        lst2: Second list

    Returns:
        New list with elements of lst1 followed by elements of lst2

    Example:
        >>> append(from_python([1, 2]), from_python([3, 4]))
        [1, 2, 3, 4]
    """
    match lst1:
        case Nil():
            return lst2
        case Cons(head=h, tail=t):
            return Cons(h, append(t, lst2))


def reverse(lst: FList[T]) -> FList[T]:
    """
    Reverse list order.

    Args:
        lst: A functional list

    Returns:
        New list with elements in reverse order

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
    """
    Apply function to each element.

    Args:
        lst: A functional list
        fn: Function to apply to each element

    Returns:
        New list with fn applied to each element

    Example:
        >>> map(from_python([1, 2, 3]), lambda x: x * 2)
        [2, 4, 6]
    """
    def _map_recursive(node: FList[T]) -> FList[U]:
        match node:
            case Nil():
                return NIL
            case Cons(head=h, tail=t):
                return Cons(fn(h), _map_recursive(t))
    return _map_recursive(lst)


def filter(lst: FList[T], predicate: Callable[[T], bool]) -> FList[T]:
    """
    Keep elements matching predicate.

    Args:
        lst: A functional list
        predicate: Function that tests each element

    Returns:
        New list with only elements where predicate returns True

    Example:
        >>> filter(from_python([1, 2, 3, 4]), lambda x: x > 2)
        [3, 4]
    """
    result: FList[T] = NIL
    # Collect matching elements, then build list in order
    matching = []
    node = lst
    while isinstance(node, Cons):
        if predicate(node.head):
            matching.append(node.head)
        node = node.tail
    # Build list from right to left
    for element in reversed(matching):
        result = Cons(element, result)
    return result


def fold(lst: FList[T], initial: R, fn: Callable[[R, T], R]) -> R:
    """
    Reduce list to single value (left-associative fold).

    Args:
        lst: A functional list
        initial: Starting accumulator value
        fn: Function (accumulator, element) -> new accumulator

    Returns:
        Final accumulated value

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
    """
    Compare two lists for equality.

    Args:
        lst1: First list
        lst2: Second list
        eq_fn: Optional custom equality function. Defaults to ==

    Returns:
        True if lists have same length and equal elements pairwise

    Example:
        >>> equals(from_python([1, 2]), from_python([1, 2]))
        True
        >>> equals(from_python([1, 2]), from_python([1, 3]))
        False
    """
    compare = eq_fn or (lambda a, b: a == b)
    node1 = lst1
    node2 = lst2
    while isinstance(node1, Cons) and isinstance(node2, Cons):
        if not compare(node1.head, node2.head):
            return False
        node1 = node1.tail
        node2 = node2.tail
    return isinstance(node1, Nil) and isinstance(node2, Nil)


def from_python(iterable) -> FList:
    """
    Create a functional list from a Python iterable.

    Args:
        iterable: Any iterable (list, tuple, generator, etc.)

    Returns:
        A functional linked list with the same elements

    Example:
        >>> from_python([1, 2, 3])
        [1, 2, 3]
        >>> from_python("abc")
        ['a', 'b', 'c']
    """
    items = list(iterable)
    result: FList = NIL
    for item in reversed(items):
        result = Cons(item, result)
    return result


def to_python(lst: FList[T]) -> list:
    """
    Convert functional list to Python list.

    Args:
        lst: A functional list

    Returns:
        Python list with same elements in same order

    Example:
        >>> to_python(from_python([1, 2, 3]))
        [1, 2, 3]
    """
    result = []
    node = lst
    while isinstance(node, Cons):
        result.append(node.head)
        node = node.tail
    return result


def take(lst: FList[T], n: int) -> FList[T]:
    """
    Create new list with first n elements.

    Args:
        lst: A functional list
        n: Number of elements to take

    Returns:
        New list with at most n elements from the start

    Example:
        >>> take(from_python([1, 2, 3, 4]), 2)
        [1, 2]
    """
    if n <= 0:
        return NIL
    match lst:
        case Nil():
            return NIL
        case Cons(head=h, tail=t):
            return Cons(h, take(t, n - 1))


def drop(lst: FList[T], n: int) -> FList[T]:
    """
    Create new list skipping first n elements.

    Args:
        lst: A functional list
        n: Number of elements to skip

    Returns:
        New list with first n elements removed (structural sharing)

    Example:
        >>> drop(from_python([1, 2, 3, 4]), 2)
        [3, 4]
    """
    node = lst
    remaining = n
    while remaining > 0 and isinstance(node, Cons):
        node = node.tail
        remaining -= 1
    return node


def flat_map(lst: FList[T], fn: Callable[[T], FList[U]]) -> FList[U]:
    """
    Apply function that returns list to each element and flatten.

    Args:
        lst: A functional list
        fn: Function that returns a list for each element

    Returns:
        Flattened list of all results

    Example:
        >>> flat_map(from_python([1, 2, 3]), lambda x: from_python([x, x*10]))
        [1, 10, 2, 20, 3, 30]
    """
    result: FList[U] = NIL
    elements = to_python(lst)
    # Process in reverse to build efficiently
    for element in reversed(elements):
        inner = fn(element)
        result = append(inner, result)
    return result


def __iter_list(lst: FList[T]) -> Iterator[T]:
    """Internal iterator over list elements."""
    node = lst
    while isinstance(node, Cons):
        yield node.head
        node = node.tail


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
