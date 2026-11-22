"""
converge — Level 0 Primitive

One input, two functions, one combined answer: converge(combine, f, g)(x) is
combine(f(x), g(x)). With identity and constant it is the third of the I, K, S
combinators; converge(combine, identity, g) is S.
"""

from typing import Callable, TypeVar

__all__ = ["converge"]

A = TypeVar("A")
B = TypeVar("B")
C = TypeVar("C")
D = TypeVar("D")


def converge(
    combine: Callable[[B, C], D],
    f: Callable[[A], B],
    g: Callable[[A], C],
) -> Callable[[A], D]:
    """Return a function that gives its input to *f* and *g* and combines the results.

    Args:
        combine: Joins the two answers.
        f: First view of the input.
        g: Second view of the input.

    Returns:
        A callable ``x -> combine(f(x), g(x))``. Nothing runs until it is called.
    """
    def _converged(a: A) -> D:
        return combine(f(a), g(a))

    return _converged
