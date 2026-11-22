"""equals -- Equality primitives.

Exports:
    equals(a, b)          Value equality for primitives; identity for objects.
    equals_to(value)      Curried predicate factory.
    deep_equals(a, b)     Recursive structural equality.

Cross-language aliases:
    equalsTo, deepEquals  camelCase forms for API consistency.

Spec deviation: ``NaN == NaN`` evaluates to True (intentional).
"""

from __future__ import annotations

import functools
import math
from typing import Any, Callable

__all__ = ["equals", "equals_to", "deep_equals", "equalsTo", "deepEquals"]

_PRIMITIVE_TYPES: tuple[type, ...] = (bool, int, float, complex, str, bytes, type(None))


# -- helpers -----------------------------------------------------------------

def _is_nan(v: Any) -> bool:
    return isinstance(v, float) and math.isnan(v)


def _kind(v: Any) -> object:
    """The type that decides equality: booleans are their own kind, int and float are one
    kind, "number" (is-type spec), and anything else is its own type."""
    if isinstance(v, bool):
        return bool
    if isinstance(v, (int, float)):
        return "number"
    return type(v)


def _leaf_equal(a: Any, b: Any) -> bool:
    """Equality of two single values, shared by equals and deep_equals so they never disagree
    (proved as deepEq_agrees_with_equals in proofs/lean): NaN equals NaN, 1 equals 1.0, and
    True does not equal 1."""
    if _is_nan(a) and _is_nan(b):
        return True
    if _kind(a) != _kind(b):
        return False
    return a == b


# -- equals ------------------------------------------------------------------

def equals(a: Any, b: Any) -> bool:
    """Value equality for primitives; identity equality for objects.

    ``NaN`` equals ``NaN`` per spec.

    Args:
        a: First value.
        b: Second value.

    Returns:
        True if equal, False otherwise.
    """
    if isinstance(a, _PRIMITIVE_TYPES) and isinstance(b, _PRIMITIVE_TYPES):
        return _leaf_equal(a, b)
    return a is b


# -- equals_to ---------------------------------------------------------------

def equals_to(value: Any) -> Callable[[Any], bool]:
    """Return a predicate testing equality against *value*.

    Compatible with ``functools.partial`` and pipeline composition::

        list(filter(equals_to(5), [3, 5, 7]))  # -> [5]

    Args:
        value: Reference value to compare against.

    Returns:
        A single-argument predicate.
    """
    if _is_nan(value):
        return _is_nan

    def _predicate(x: Any) -> bool:
        return equals(value, x)

    _predicate.__name__ = f"equals_to({value!r})"
    _predicate.__qualname__ = _predicate.__name__
    return _predicate


# -- deep_equals -------------------------------------------------------------

def deep_equals(a: Any, b: Any, _seen: set[tuple[int, int]] | None = None) -> bool:
    """Recursive structural equality for nested collections.

    Handles dicts, lists, tuples, sets, frozensets, and objects with
    ``__dict__``.  Circular references are detected and do not cause
    infinite recursion.

    Args:
        a: First value.
        b: Second value.

    Returns:
        True when structurally equal, False otherwise.
    """
    # NaN == NaN
    if _is_nan(a) and _is_nan(b):
        return True

    # None
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False

    # Single values: the same rule as equals (1 equals 1.0; True does not equal 1)
    if isinstance(a, _PRIMITIVE_TYPES) and isinstance(b, _PRIMITIVE_TYPES):
        return _leaf_equal(a, b)

    # Containers: exact type match (a list is not a tuple, a dict is not an object)
    if type(a) is not type(b):
        return False

    # Circular-reference guard
    if _seen is None:
        _seen = set()
    pair_id = (id(a), id(b))
    if pair_id in _seen:
        return True
    _seen.add(pair_id)

    if isinstance(a, dict):
        if a.keys() != b.keys():
            return False
        return all(deep_equals(a[k], b[k], _seen) for k in a)

    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return False
        return all(deep_equals(x, y, _seen) for x, y in zip(a, b))

    if isinstance(a, (set, frozenset)):
        return a == b

    # Generic objects
    if hasattr(a, "__dict__") and hasattr(b, "__dict__"):
        return deep_equals(a.__dict__, b.__dict__, _seen)

    return a == b


# -- aliases -----------------------------------------------------------------
equalsTo = equals_to
deepEquals = deep_equals
