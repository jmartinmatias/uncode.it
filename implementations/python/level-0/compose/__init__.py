"""compose — Function composition primitives.

compose(f, g)         → function(x) → g(f(x))        left-to-right
compose_right(f, g)   → function(x) → f(g(x))        right-to-left (math convention)
compose_all(*fns)     → function(x) → result          N-ary left-to-right
"""

from __future__ import annotations

import functools
from typing import Any, Callable, TypeVar

__all__ = ["compose", "compose_right", "compose_all"]

T = TypeVar("T")
U = TypeVar("U")
V = TypeVar("V")


def compose(f: Callable[[T], U], g: Callable[[U], V]) -> Callable[[T], V]:
    """Compose two functions left-to-right: compose(f, g)(x) == g(f(x)).

    Applies *f* first, then passes the result to *g*.

    Args:
        f: The first function to apply.
        g: The second function to apply to f's result.

    Returns:
        A new callable that applies f then g.

    Examples:
        >>> double = lambda x: x * 2
        >>> add1 = lambda x: x + 1
        >>> compose(double, add1)(5)   # 5*2=10, 10+1=11
        11
    """
    @functools.wraps(f)
    def _composed(x: T) -> V:
        return g(f(x))

    return _composed


def compose_right(f: Callable[[U], V], g: Callable[[T], U]) -> Callable[[T], V]:
    """Compose two functions right-to-left: compose_right(f, g)(x) == f(g(x)).

    Applies *g* first, then passes the result to *f* (traditional math notation).

    Args:
        f: The outer function (applied second).
        g: The inner function (applied first).

    Returns:
        A new callable that applies g then f.

    Examples:
        >>> double = lambda x: x * 2
        >>> add1 = lambda x: x + 1
        >>> compose_right(add1, double)(5)   # double(5)=10, add1(10)=11
        11
    """
    @functools.wraps(f)
    def _composed(x: T) -> V:
        return f(g(x))

    return _composed


def compose_all(*fns: Callable[..., Any]) -> Callable[..., Any]:
    """Compose any number of functions left-to-right.

    compose_all(f, g, h)(x) == h(g(f(x)))
    compose_all()            == identity  (returns value unchanged)
    compose_all(f)           == f

    Args:
        *fns: Functions to compose in left-to-right order.

    Returns:
        A single callable that threads a value through all functions in order.

    Examples:
        >>> add1 = lambda x: x + 1
        >>> double = lambda x: x * 2
        >>> square = lambda x: x ** 2
        >>> compose_all(add1, double, square)(3)   # add1→4, double→8, square→64
        64
        >>> compose_all()(42)   # identity
        42
    """
    if not fns:
        return lambda x: x

    if len(fns) == 1:
        return fns[0]

    return functools.reduce(compose, fns)
