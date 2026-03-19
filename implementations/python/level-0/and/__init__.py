"""and -- Level 0 Primitive.

Logical conjunction with short-circuit evaluation and predicate combining.

Exports:
    and_(a, b)                  Direct short-circuit conjunction.
    combine_predicates(*preds)  N-ary predicate combiner (all must pass).
"""

from __future__ import annotations

import functools
from typing import Any, Callable, TypeVar

__all__ = ["and_", "combine_predicates"]

T = TypeVar("T")

Predicate = Callable[[T], bool]


def and_(a: Any, b: Any) -> bool:
    """Short-circuit conjunction of two values.

    Args:
        a: First operand.
        b: Second operand.

    Returns:
        True when both *a* and *b* are truthy.
    """
    return bool(a and b)


def combine_predicates(*predicates: Predicate[T]) -> Predicate[T]:
    """Combine predicates into one that requires all to pass.

    Uses ``all()`` with a generator for lazy short-circuit evaluation --
    stops at the first predicate that returns False.

    An empty predicate list yields vacuous truth (always True).

    The returned predicate is itself composable: it can be passed to
    another ``combine_predicates`` call or used with ``functools.partial``.

    Args:
        *predicates: Zero or more single-argument predicate callables.

    Returns:
        A predicate returning True only when every supplied predicate
        returns True for the same input.
    """
    # Fast paths avoid closure overhead for common cases.
    if not predicates:
        return _always_true

    if len(predicates) == 1:
        pred = predicates[0]

        @functools.wraps(pred)
        def _single(x: T) -> bool:
            return bool(pred(x))

        return _single

    # Bind to local for tight inner loop.
    preds = predicates

    def _combined(x: T) -> bool:
        return all(p(x) for p in preds)

    _combined.__name__ = "combined_predicate"
    _combined.__qualname__ = "combined_predicate"
    _combined.__doc__ = (
        f"Conjunction of {len(preds)} predicate(s). "
        "Returns True only when all pass."
    )
    return _combined


def _always_true(_x: Any) -> bool:
    """Vacuous truth predicate -- always returns True."""
    return True
