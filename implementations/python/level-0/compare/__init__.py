"""
compare — Level 0 Primitive

Ordering comparison: determines the relative order of two values.
"""

from typing import Callable, Literal, TypeVar

__all__ = ["compare", "compare_by", "reverse_compare"]

T = TypeVar("T")
U = TypeVar("U")

Ordering = Literal[-1, 0, 1]
Comparator = Callable[[T, T], Ordering]  # type: ignore[type-arg]


def compare(a: T, b: T) -> Ordering:
    """Return -1 if a < b, 0 if a == b, 1 if a > b.

    Works with any type that supports ``<`` and ``==`` (numbers, strings, etc.).

    Args:
        a: Left-hand value.
        b: Right-hand value.

    Returns:
        -1, 0, or 1 representing the relative order of *a* to *b*.
    """
    if a < b:   # type: ignore[operator]
        return -1
    if a == b:
        return 0
    return 1


def compare_by(fn: Callable[[T], U]) -> Comparator:
    """Build a comparator that orders values by a derived key.

    ``compare_by(fn)(a, b) ≡ compare(fn(a), fn(b))``

    Args:
        fn: Key-extraction function applied to each value before comparing.

    Returns:
        A comparator that compares two values by their derived keys.
    """
    def comparator(a: T, b: T) -> Ordering:
        return compare(fn(a), fn(b))

    return comparator


def reverse_compare(cmp: Comparator) -> Comparator:
    """Flip the ordering of *cmp*.

    ``reverse_compare(cmp)(a, b) ≡ cmp(b, a)``

    Args:
        cmp: A comparator function to invert.

    Returns:
        A new comparator whose ordering is the opposite of *cmp*.
    """
    def reversed_cmp(a: T, b: T) -> Ordering:
        return cmp(b, a)

    return reversed_cmp
