"""
is_type — Type inspection primitives for uncode.it.

Exports:
  is_type(value)          Returns a string type tag: "number", "string",
                          "boolean", "function", "pair", "list", "nothing",
                          or "object".
  is_number(value)        True if value is an int or float (not bool).
  is_string(value)        True if value is a str.
  is_bool(value)          True if value is a bool.
  is_function(value)      True if value is callable.
  is_list(value)          True if value is a list.
  is_pair(value)          True if value is a Pair (duck-typed via fst/snd attrs).
  is_nothing_type(value)  True if value is None (the "nothing" sentinel).

Cross-language aliases:
  isType, isNumber, isString, isBool, isFunction, isList, isPair,
  isNothingType — camelCase aliases for cross-language API consistency.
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


# ---------------------------------------------------------------------------
# Type tag constants
# ---------------------------------------------------------------------------

_TAG_NUMBER = "number"
_TAG_STRING = "string"
_TAG_BOOLEAN = "boolean"
_TAG_FUNCTION = "function"
_TAG_PAIR = "pair"
_TAG_LIST = "list"
_TAG_NOTHING = "nothing"
_TAG_OBJECT = "object"


# ---------------------------------------------------------------------------
# is_type
# ---------------------------------------------------------------------------

def is_type(value: Any) -> str:
    """Return the type tag for *value*.

    Tags are resolved in this priority order so that Python subclassing
    (bool < int) and duck-typing do not produce surprises:

    1. None         -> "nothing"
    2. bool         -> "boolean"   (before int; bool is a subclass of int)
    3. int / float  -> "number"
    4. str          -> "string"
    5. Pair         -> "pair"      (duck-typed via fst/snd attributes)
    6. list         -> "list"
    7. callable     -> "function"  (checked after list/pair to avoid false positives)
    8. anything else -> "object"

    Args:
        value: Any Python value.

    Returns:
        A lowercase string type tag.
    """
    if value is None:
        return _TAG_NOTHING
    if isinstance(value, bool):          # must precede int check
        return _TAG_BOOLEAN
    if isinstance(value, (int, float)):
        return _TAG_NUMBER
    if isinstance(value, str):
        return _TAG_STRING
    if hasattr(value, 'fst') and hasattr(value, 'snd'):
        return _TAG_PAIR
    if isinstance(value, list):
        return _TAG_LIST
    if callable(value):
        return _TAG_FUNCTION
    return _TAG_OBJECT


# ---------------------------------------------------------------------------
# Predicates — direct checks (no double dispatch through is_type)
# ---------------------------------------------------------------------------

def is_number(value: Any) -> bool:
    """Return True if *value* is a number (int or float, not bool).

    Args:
        value: Any Python value.

    Returns:
        True for int/float values (excluding bool), False otherwise.
    """
    return not isinstance(value, bool) and isinstance(value, (int, float))


def is_string(value: Any) -> bool:
    """Return True if *value* is a string.

    Args:
        value: Any Python value.

    Returns:
        True for str values, False otherwise.
    """
    return isinstance(value, str)


def is_bool(value: Any) -> bool:
    """Return True if *value* is a boolean.

    Args:
        value: Any Python value.

    Returns:
        True for bool values, False otherwise.
    """
    return isinstance(value, bool)


def is_function(value: Any) -> bool:
    """Return True if *value* is callable (function, lambda, class with __call__).

    Values that match a more specific type tag (list, pair) are not considered
    functions even if they happen to be callable.

    Args:
        value: Any Python value.

    Returns:
        True for callable values that are not None, bool, int, float, str,
        list, or pair, False otherwise.
    """
    if value is None or isinstance(value, (bool, int, float, str, list)):
        return False
    if hasattr(value, 'fst') and hasattr(value, 'snd'):
        return False
    return callable(value)


def is_list(value: Any) -> bool:
    """Return True if *value* is a list.

    Args:
        value: Any Python value.

    Returns:
        True for list values, False otherwise.
    """
    return isinstance(value, list)


def is_pair(value: Any) -> bool:
    """Return True if *value* is a Pair (duck-typed via fst/snd attributes).

    Args:
        value: Any Python value.

    Returns:
        True for objects with both ``fst`` and ``snd`` attributes, False otherwise.
    """
    return hasattr(value, 'fst') and hasattr(value, 'snd')


def is_nothing_type(value: Any) -> bool:
    """Return True if *value* is the nothing sentinel (None).

    Args:
        value: Any Python value.

    Returns:
        True when value is None, False otherwise.
    """
    return value is None


# ---------------------------------------------------------------------------
# camelCase aliases (cross-language API consistency)
# ---------------------------------------------------------------------------
isType = is_type
isNumber = is_number
isString = is_string
isBool = is_bool
isFunction = is_function
isList = is_list
isPair = is_pair
isNothingType = is_nothing_type
