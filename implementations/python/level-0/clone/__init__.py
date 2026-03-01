"""
clone — Deep copy with isolation guarantee.

Creates an independent deep copy of a value. Ensures downstream mutations
cannot affect the original. Without clone, composition with impure functions
is unsafe.
"""

from __future__ import annotations

import re
import types
from datetime import date, datetime
from typing import Any

_FUNCTION_TYPES = (
    types.FunctionType,
    types.BuiltinFunctionType,
    types.MethodType,
    types.BuiltinMethodType,
)


def clone(value: Any) -> Any:
    """
    Create an independent deep copy of a value.

    - Primitives (int, float, str, bool, None, bytes): returned as-is
    - dicts: recursively copied as plain dicts (class prototype not preserved)
    - lists: recursively copied, each element cloned
    - tuples: new tuple with cloned elements
    - sets: new set with cloned elements
    - datetime/date: new instance with same values
    - re.Pattern: new Pattern with same pattern and flags
    - functions: returned as-is (not cloned)
    - Circular references: detected and preserved (no infinite loop)

    Args:
        value: Any value to clone.

    Returns:
        A structurally identical but referentially independent copy.
    """
    return _clone_inner(value, {})


def _clone_inner(value: Any, seen: dict[int, Any]) -> Any:
    """Recursive clone helper tracking circular references by object id."""

    # None — returned as-is
    if value is None:
        return value

    # Primitives — immutable, returned as-is
    if isinstance(value, (bool, int, float, str, bytes, complex)):
        return value

    # Functions — returned as-is (not cloned)
    if isinstance(value, _FUNCTION_TYPES):
        return value

    # Circular reference guard
    obj_id = id(value)
    if obj_id in seen:
        return seen[obj_id]

    # datetime (must precede date since datetime subclasses date)
    if isinstance(value, datetime):
        cloned = datetime(
            value.year, value.month, value.day,
            value.hour, value.minute, value.second,
            value.microsecond, value.tzinfo,
        )
        seen[obj_id] = cloned
        return cloned

    # date
    if isinstance(value, date):
        cloned = date(value.year, value.month, value.day)
        seen[obj_id] = cloned
        return cloned

    # re.Pattern — new Pattern with same pattern and flags
    if isinstance(value, re.Pattern):
        cloned = re.compile(value.pattern, value.flags)
        seen[obj_id] = cloned
        return cloned

    # set — new set with cloned elements
    if isinstance(value, set):
        cloned_set: set = set()
        seen[obj_id] = cloned_set
        for item in value:
            cloned_set.add(_clone_inner(item, seen))
        return cloned_set

    # frozenset — immutable container of hashable items, returned as-is
    if isinstance(value, frozenset):
        return value

    # tuple — new tuple with cloned elements
    # (self-referential tuples cannot exist in Python, so no circular ref risk)
    if isinstance(value, tuple):
        cloned_tuple = tuple(_clone_inner(item, seen) for item in value)
        seen[obj_id] = cloned_tuple
        return cloned_tuple

    # list — recursively copied
    if isinstance(value, list):
        cloned_list: list = []
        seen[obj_id] = cloned_list
        for item in value:
            cloned_list.append(_clone_inner(item, seen))
        return cloned_list

    # dict — recursively copied, keys cloned too
    if isinstance(value, dict):
        cloned_dict: dict = {}
        seen[obj_id] = cloned_dict
        for k, v in value.items():
            cloned_dict[_clone_inner(k, seen)] = _clone_inner(v, seen)
        return cloned_dict

    # Class instance — produce plain dict from __dict__ (prototype not preserved)
    if hasattr(value, "__dict__"):
        cloned_obj: dict = {}
        seen[obj_id] = cloned_obj
        for k, v in value.__dict__.items():
            cloned_obj[k] = _clone_inner(v, seen)
        return cloned_obj

    # Fallback — return as-is
    return value
