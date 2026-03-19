"""is_type -- Type inspection primitives.

Exports:
    is_type(value)            String type tag.
    is_number / is_string / is_bool / is_function / is_list / is_pair /
    is_nothing_type           Boolean type predicates.

Cross-language aliases (camelCase):
    isType, isNumber, isString, isBool, isFunction, isList, isPair,
    isNothingType.

All predicates are pure functions compatible with ``functools.partial``,
``filter``, and pipeline composition.
"""

from __future__ import annotations

from typing import Any

__all__ = [
    "is_type",
    "is_number",
    "is_string",
    "is_bool",
    "is_function",
    "is_list",
    "is_pair",
    "is_nothing_type",
    "isType",
    "isNumber",
    "isString",
    "isBool",
    "isFunction",
    "isList",
    "isPair",
    "isNothingType",
]


# -- type tag constants (interned strings) -----------------------------------

_NUMBER: str = "number"
_STRING: str = "string"
_BOOLEAN: str = "boolean"
_FUNCTION: str = "function"
_PAIR: str = "pair"
_LIST: str = "list"
_NOTHING: str = "nothing"
_OBJECT: str = "object"


# -- is_type -----------------------------------------------------------------

def is_type(value: Any) -> str:
    """Return a type tag string for *value*.

    Resolution order (most-specific first):
        1. None       -> ``"nothing"``
        2. bool       -> ``"boolean"``  (before int; bool subclasses int)
        3. int/float  -> ``"number"``
        4. str        -> ``"string"``
        5. Pair       -> ``"pair"``     (duck-typed via ``fst``/``snd``)
        6. list       -> ``"list"``
        7. callable   -> ``"function"``
        8. fallback   -> ``"object"``

    Args:
        value: Any Python value.

    Returns:
        A lowercase string type tag.
    """
    if value is None:
        return _NOTHING
    if isinstance(value, bool):
        return _BOOLEAN
    if isinstance(value, (int, float)):
        return _NUMBER
    if isinstance(value, str):
        return _STRING
    if _is_pair(value):
        return _PAIR
    if isinstance(value, list):
        return _LIST
    if callable(value):
        return _FUNCTION
    return _OBJECT


# -- predicates --------------------------------------------------------------

def is_number(value: Any) -> bool:
    """True for int/float values (excluding bool)."""
    return not isinstance(value, bool) and isinstance(value, (int, float))


def is_string(value: Any) -> bool:
    """True for str values."""
    return isinstance(value, str)


def is_bool(value: Any) -> bool:
    """True for bool values."""
    return isinstance(value, bool)


def is_function(value: Any) -> bool:
    """True for callable values that are not a more specific type."""
    if value is None or isinstance(value, (bool, int, float, str, list)):
        return False
    if _is_pair(value):
        return False
    return callable(value)


def is_list(value: Any) -> bool:
    """True for list values."""
    return isinstance(value, list)


def is_pair(value: Any) -> bool:
    """True for Pair objects (duck-typed via ``fst``/``snd`` attributes)."""
    return _is_pair(value)


def is_nothing_type(value: Any) -> bool:
    """True when *value* is ``None`` (the nothing sentinel)."""
    return value is None


# -- internal helpers --------------------------------------------------------

def _is_pair(value: Any) -> bool:
    """Duck-type check for Pair (has both ``fst`` and ``snd``)."""
    return hasattr(value, "fst") and hasattr(value, "snd")


# -- camelCase aliases -------------------------------------------------------
isType = is_type
isNumber = is_number
isString = is_string
isBool = is_bool
isFunction = is_function
isList = is_list
isPair = is_pair
isNothingType = is_nothing_type
