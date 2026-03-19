"""not -- Level 0 Axiom.

Logical negation. Inverts a boolean value and wraps predicates to invert
their results.

Exports:
    not_(value)        Direct boolean negation.
    not_fn(predicate)  Predicate inverter: not_fn(is_even) -> is_odd.
"""

from __future__ import annotations

import functools
from typing import Callable, TypeVar

__all__ = ["not_", "not_fn"]

T = TypeVar("T")

Predicate = Callable[[T], bool]


def not_(value: bool) -> bool:
    """Negate a boolean value.

    Args:
        value: Boolean to invert.

    Returns:
        The logical negation of *value*.
    """
    return not value


def not_fn(predicate: Predicate[T]) -> Predicate[T]:
    """Wrap a predicate to invert its result.

    The returned function preserves the input signature of the original
    predicate.  Double negation is eliminated:
    ``not_fn(not_fn(pred))(x) == pred(x)``.

    The result is ``functools.partial``-compatible and pipeline-friendly.

    Args:
        predicate: A single-argument predicate callable.

    Returns:
        A new predicate returning the opposite of *predicate*.
    """

    @functools.wraps(predicate)
    def _inverted(x: T) -> bool:
        return not predicate(x)

    return _inverted
