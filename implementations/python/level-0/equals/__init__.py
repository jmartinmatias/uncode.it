"""
equals — Equality primitives for uncode.it.

Three exports:
  equals(a, b)          Value equality for primitives; identity (reference)
                        equality for objects — analogous to JavaScript's ===.
  equals_to(value)      Curried predicate factory: equals_to(5)(5) → True.
  deep_equals(a, b)     Recursive structural equality for nested collections.

Spec deviations from IEEE 754 (intentional, per SPEC.md):
  NaN equals NaN → True

Cross-language aliases:
  equalsTo   → equals_to
  deepEquals → deep_equals
  These camelCase aliases exist for cross-language API consistency.
"""

from __future__ import annotations

import math
from typing import Any, Callable

__all__ = ["equals", "equals_to", "deep_equals", "equalsTo", "deepEquals"]

# Types that are compared by value in equals().
_PRIMITIVE_TYPES = (bool, int, float, complex, str, bytes, type(None))


def _is_nan(v: Any) -> bool:
    return isinstance(v, float) and math.isnan(v)


# ---------------------------------------------------------------------------
# equals
# ---------------------------------------------------------------------------

def equals(a: Any, b: Any) -> bool:
    """Value equality for primitives; identity equality for objects.

    - Primitives (int, float, str, bool, bytes, None): compared with ==.
    - Everything else (dicts, lists, instances, …): compared with ``is``.
    - NaN equals NaN (spec override of IEEE 754).

    Args:
        a: First value.
        b: Second value.

    Returns:
        True if equal per the rules above, False otherwise.
    """
    if _is_nan(a) and _is_nan(b):
        return True
    if isinstance(a, _PRIMITIVE_TYPES) and isinstance(b, _PRIMITIVE_TYPES):
        return a == b
    return a is b


# ---------------------------------------------------------------------------
# equals_to
# ---------------------------------------------------------------------------

def equals_to(value: Any) -> Callable[[Any], bool]:
    """Return a predicate that tests equality against *value* using equals().

    Useful for select/filter pipelines::

        list(filter(equals_to(5), [3, 5, 7]))  # → [5]

    Args:
        value: The reference value to compare against.

    Returns:
        A single-argument callable that returns True when its argument
        equals *value*.
    """
    def predicate(x: Any) -> bool:
        return equals(value, x)
    return predicate


# ---------------------------------------------------------------------------
# deep_equals
# ---------------------------------------------------------------------------

def deep_equals(a: Any, b: Any, _seen: set[tuple[int, int]] | None = None) -> bool:
    """Recursive structural equality for nested collections.

    - Two dicts are deeply equal when they have the same keys and each
      corresponding value is deeply equal.
    - Two lists/tuples are deeply equal when they have the same length and
      each element is deeply equal.
    - Sets/frozensets use value equality (elements must be hashable).
    - Objects with ``__dict__`` are compared by comparing their attribute dicts.
    - Circular references are detected via (id(a), id(b)) pairs and do not
      cause infinite recursion.
    - NaN equals NaN (spec override of IEEE 754).

    Args:
        a: First value.
        b: Second value.
        _seen: Internal memo set for cycle detection (do not pass).

    Returns:
        True if the two values are structurally equal, False otherwise.
    """
    if _seen is None:
        _seen = set()

    # NaN == NaN per spec
    if _is_nan(a) and _is_nan(b):
        return True

    # None is only equal to None
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False

    # Types must match exactly (bool is subclass of int, so bool vs int → False)
    if type(a) is not type(b):
        return False

    # Primitives: value equality
    if isinstance(a, _PRIMITIVE_TYPES):
        return a == b

    # Circular reference guard
    pair = (id(a), id(b))
    if pair in _seen:
        # We've already started comparing this exact pair — assume equal to
        # avoid infinite recursion (same circular structure on both sides).
        return True
    _seen.add(pair)

    if isinstance(a, dict):
        if a.keys() != b.keys():
            return False
        return all(deep_equals(a[k], b[k], _seen) for k in a)

    if isinstance(a, (list, tuple)):
        if len(a) != len(b):
            return False
        return all(deep_equals(x, y, _seen) for x, y in zip(a, b))

    if isinstance(a, (set, frozenset)):
        # All elements must be hashable; == gives structural equality.
        return a == b

    # Generic objects: compare attribute dictionaries.
    if hasattr(a, "__dict__") and hasattr(b, "__dict__"):
        return deep_equals(a.__dict__, b.__dict__, _seen)

    # Final fallback (e.g. custom __eq__ objects without __dict__)
    return a == b


# ---------------------------------------------------------------------------
# camelCase aliases (cross-language consistency)
# ---------------------------------------------------------------------------
equalsTo = equals_to
deepEquals = deep_equals
