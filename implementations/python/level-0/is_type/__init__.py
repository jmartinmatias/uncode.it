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
  is_pair(value)          True if value is a Pair.
  is_nothing_type(value)  True if value is None (the "nothing" sentinel).

The Pair namedtuple is defined here as the canonical two-element container;
the pair primitive imports it from this module.
"""

from __future__ import annotations

from collections import namedtuple
from typing import Any, Callable

# ---------------------------------------------------------------------------
# Pair — the canonical two-value container
# ---------------------------------------------------------------------------

Pair = namedtuple("Pair", ["first", "second"])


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

    1. None         → "nothing"
    2. bool         → "boolean"   (before int; bool is a subclass of int)
    3. int / float  → "number"
    4. str          → "string"
    5. Pair         → "pair"
    6. list         → "list"
    7. callable     → "function"
    8. anything else → "object"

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
    if isinstance(value, Pair):
        return _TAG_PAIR
    if isinstance(value, list):
        return _TAG_LIST
    if callable(value):
        return _TAG_FUNCTION
    return _TAG_OBJECT


# ---------------------------------------------------------------------------
# Predicates — specialisations of is_type
# ---------------------------------------------------------------------------

def is_number(value: Any) -> bool:
    """Return True if *value* is a number (int or float, not bool).

    Args:
        value: Any Python value.

    Returns:
        True when is_type(value) == "number".
    """
    return is_type(value) == _TAG_NUMBER


def is_string(value: Any) -> bool:
    """Return True if *value* is a string.

    Args:
        value: Any Python value.

    Returns:
        True when is_type(value) == "string".
    """
    return is_type(value) == _TAG_STRING


def is_bool(value: Any) -> bool:
    """Return True if *value* is a boolean.

    Args:
        value: Any Python value.

    Returns:
        True when is_type(value) == "boolean".
    """
    return is_type(value) == _TAG_BOOLEAN


def is_function(value: Any) -> bool:
    """Return True if *value* is callable (function, lambda, class with __call__).

    Args:
        value: Any Python value.

    Returns:
        True when is_type(value) == "function".
    """
    return is_type(value) == _TAG_FUNCTION


def is_list(value: Any) -> bool:
    """Return True if *value* is a list.

    Args:
        value: Any Python value.

    Returns:
        True when is_type(value) == "list".
    """
    return is_type(value) == _TAG_LIST


def is_pair(value: Any) -> bool:
    """Return True if *value* is a Pair.

    Args:
        value: Any Python value.

    Returns:
        True when is_type(value) == "pair".
    """
    return is_type(value) == _TAG_PAIR


def is_nothing_type(value: Any) -> bool:
    """Return True if *value* is the nothing sentinel (None).

    Args:
        value: Any Python value.

    Returns:
        True when is_type(value) == "nothing".
    """
    return is_type(value) == _TAG_NOTHING


# ---------------------------------------------------------------------------
# camelCase aliases (cross-language consistency)
# ---------------------------------------------------------------------------
isType = is_type
isNumber = is_number
isString = is_string
isBool = is_bool
isFunction = is_function
isList = is_list
isPair = is_pair
isNothingType = is_nothing_type
