"""or -- Level 0 Primitive.

Logical disjunction with short-circuit evaluation and predicate combining.

Exports:
    or_(a, b)                  Direct short-circuit disjunction.
    or_fn(pred1, pred2)        Binary predicate combiner (at least one must pass).
    or_all(*predicates)        N-ary predicate combiner (at least one must pass).
"""

from __future__ import annotations

from typing import Any, Callable, TypeVar

__all__ = ["or_", "or_fn", "or_all"]

T = TypeVar("T")

Predicate = Callable[[T], bool]


def or_(a: Any, b: Any) -> bool:
    """Short-circuit disjunction of two values.

    When *a* is truthy, *b* is never evaluated (if *b* is a thunk).

    Args:
        a: First operand.
        b: Second operand.

    Returns:
        True when at least one operand is truthy.
    """
    return bool(a or b)


def or_fn(pred1: Predicate[T], pred2: Predicate[T]) -> Predicate[T]:
    """Combine two predicates with logical OR.

    Short-circuits: if *pred1* returns True, *pred2* is never called.

    Args:
        pred1: First predicate.
        pred2: Second predicate.

    Returns:
        A predicate returning True when at least one input predicate
        returns True.
    """

    def _combined(x: T) -> bool:
        return pred1(x) or pred2(x)

    _combined.__name__ = "or_predicate"
    _combined.__qualname__ = "or_predicate"
    return _combined


def or_all(*predicates: Predicate[T]) -> Predicate[T]:
    """Combine N predicates with logical OR.

    Short-circuits at the first predicate that returns True.
    An empty predicate list yields vacuous falsehood (always False).

    The returned predicate is itself composable and
    ``functools.partial``-compatible.

    Args:
        *predicates: Zero or more single-argument predicate callables.

    Returns:
        A predicate returning True when any supplied predicate returns
        True for the same input.
    """
    if not predicates:
        return _always_false

    if len(predicates) == 1:
        pred = predicates[0]

        def _single(x: T) -> bool:
            return bool(pred(x))

        _single.__name__ = "or_predicate"
        _single.__qualname__ = "or_predicate"
        return _single

    # Bind to local for tight inner loop.
    preds = predicates

    def _combined(x: T) -> bool:
        return any(p(x) for p in preds)

    _combined.__name__ = "or_predicate"
    _combined.__qualname__ = "or_predicate"
    _combined.__doc__ = (
        f"Disjunction of {len(preds)} predicate(s). "
        "Returns True when any passes."
    )
    return _combined


def _always_false(_x: Any) -> bool:
    """Vacuous falsehood predicate -- always returns False."""
    return False
