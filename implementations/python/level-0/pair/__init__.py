"""pair — The simplest possible container: two values, together.

A Pair holds exactly two values (first and second) and is immutable.
Everything more complex — lists, maps, trees — can be built from pairs.

Usage::

    p = pair(1, "hello")
    first(p)   # 1
    second(p)  # "hello"
    map_pair(lambda x: x + 1, str.upper, p)  # pair(2, "HELLO")
"""

from __future__ import annotations

from typing import Any, Callable, NamedTuple

__all__ = ["Pair", "pair", "first", "second", "map_pair"]


class Pair(NamedTuple):
    """An immutable container holding exactly two values."""

    fst: Any
    snd: Any


def pair(first: Any, second: Any) -> Pair:
    """Create a Pair from two values.

    Args:
        first: The first element.
        second: The second element.

    Returns:
        An immutable Pair containing both values.
    """
    return Pair(first, second)


def first(p: Pair) -> Any:
    """Return the first element of a Pair.

    Args:
        p: A Pair.

    Returns:
        The first value stored in the pair.
    """
    return p.fst


def second(p: Pair) -> Any:
    """Return the second element of a Pair.

    Args:
        p: A Pair.

    Returns:
        The second value stored in the pair.
    """
    return p.snd


def map_pair(fn1: Callable[[Any], Any], fn2: Callable[[Any], Any], p: Pair) -> Pair:
    """Apply fn1 to the first element and fn2 to the second, returning a new Pair.

    Args:
        fn1: Function applied to the first element.
        fn2: Function applied to the second element.
        p: The source Pair.

    Returns:
        A new Pair with transformed values.
    """
    return Pair(fn1(p.fst), fn2(p.snd))
