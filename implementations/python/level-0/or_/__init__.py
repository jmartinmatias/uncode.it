"""or_ — Logical disjunction and predicate combination.

Three exports:
  or_(a, b)           → bool     — direct logical OR
  or_fn(p1, p2)       → callable — binary predicate combiner (short-circuit)
  or_all(*predicates) → callable — N-ary predicate combiner (any(), vacuously false)
"""

from __future__ import annotations

from typing import Any, Callable

__all__ = ["or_", "or_fn", "or_all"]


def or_(a: Any, b: Any) -> bool:
    """Return True if either *a* or *b* is truthy.

    Uses Python's short-circuiting ``or``: if *a* is truthy, *b* is not
    coerced to bool.

    Args:
        a: First value.
        b: Second value.

    Returns:
        True if at least one of *a* or *b* is truthy, False otherwise.
    """
    return bool(a) or bool(b)


def or_fn(
    pred1: Callable[[Any], bool],
    pred2: Callable[[Any], bool],
) -> Callable[[Any], bool]:
    """Combine two predicates with logical OR.

    Returns a new predicate that returns True if ``pred1(x)`` **or**
    ``pred2(x)`` is True.  Short-circuits: *pred2* is never called when
    *pred1* returns True.

    Args:
        pred1: First predicate.
        pred2: Second predicate.

    Returns:
        A callable ``f(x) -> bool`` equivalent to ``pred1(x) or pred2(x)``.
    """
    def combined(x: Any) -> bool:
        return bool(pred1(x)) or bool(pred2(x))

    return combined


def or_all(*predicates: Callable[[Any], bool]) -> Callable[[Any], bool]:
    """Combine any number of predicates with logical OR.

    Returns a predicate that returns True if **any** of the given predicates
    returns True for the input.  Uses a generator with ``any()`` for lazy,
    short-circuiting evaluation — stops at the first truthy predicate.

    With zero predicates the returned predicate always returns False
    (vacuous: no condition is satisfied).

    Args:
        *predicates: Zero or more predicate callables.

    Returns:
        A callable ``f(x) -> bool`` that returns True if any predicate
        is satisfied.
    """
    def combined(x: Any) -> bool:
        return any(bool(p(x)) for p in predicates)

    return combined
