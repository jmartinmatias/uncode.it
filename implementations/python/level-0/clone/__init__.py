"""
clone — Deep copy primitive for uncode.it.

Creates an independent deep copy of a value, guaranteeing that downstream
mutations cannot affect the original. Uses Python's stdlib ``copy`` module
as the canonical implementation — the idiomatic Python way.
"""

from __future__ import annotations

import copy
from typing import Any

__all__ = ["clone"]


def clone(value: Any) -> Any:
    """Create an independent deep copy of a value.

    Delegates to ``copy.deepcopy``, the idiomatic Python deep-clone primitive.
    Behaviour by type:

    - Primitives (int, float, str, bool, None, bytes): returned as-is (immutable)
    - Functions: returned as-is — deepcopy treats callables as atomic
    - Lists, tuples, dicts, sets: recursively deep copied; all nested objects
      are new references independent of the original
    - datetime, date: new instance with identical values
    - re.Pattern: immutable; deepcopy returns the cached singleton
    - Circular references: detected via memo dict and preserved in the clone
    - Class instances: deep copied preserving their type (Pythonic behaviour)

    Args:
        value: Any value to clone.

    Returns:
        A structurally identical, referentially independent copy.
        Primitives, functions, and immutable singletons are the only values
        that may share identity with the original.
    """
    return copy.deepcopy(value)
