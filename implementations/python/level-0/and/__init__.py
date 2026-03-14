"""
and — Level 0 Primitive

Logical conjunction with short-circuit evaluation and predicate combining.
"""

from __future__ import annotations

import functools
from typing import Callable, TypeVar

__all__ = ["and_", "combine_predicates"]

T = TypeVar("T")


def and_(a: bool, b: bool) -> bool:
    """Direct short-circuit conjunction of two boolean values.

    Python's native ``and`` operator provides short-circuit semantics:
    if *a* is falsy, *b* is never further evaluated in compound expressions.

    Args:
        a: First operand.
        b: Second operand.

    Returns:
        True if both *a* and *b* are truthy, False otherwise.
    """
    return bool(a and b)


def combine_predicates(*predicates: Callable[[T], bool]) -> Callable[[T], bool]:
    """Combine any number of predicates into one: all must return True.

    Uses ``all()`` with a generator expression for lazy short-circuit
    evaluation — stops at the first predicate that returns False.
    An empty predicate list returns True for any input (vacuous truth).

    Args:
        *predicates: Zero or more single-argument predicate callables.

    Returns:
        A new predicate that returns True only when every given predicate
        returns True for the same input.
    """
    @functools.wraps(combine_predicates)
    def combined(x: T) -> bool:
        return all(pred(x) for pred in predicates)

    combined.__name__ = "combined_predicate"
    combined.__doc__ = (
        "Conjunction of %d predicate(s). "
        "Returns True only when all pass." % len(predicates)
    )
    return combined
