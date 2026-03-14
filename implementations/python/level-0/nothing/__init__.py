"""
nothing — The absence of a value.

Exports:
  nothing                          → None (the singleton absence value)
  is_nothing(value) -> bool        → True if value is nothing
  with_default(value, fallback)    → fallback if value is nothing, else value
"""

from __future__ import annotations

from typing import Optional, TypeVar

__all__ = ["nothing", "is_nothing", "with_default"]

T = TypeVar("T")

# In Python, None is the idiomatic singleton representing "no value".
nothing: None = None


def is_nothing(value: object) -> bool:
    """Return True only if *value* is nothing (None).

    Zero, empty string, and False are all real values — not nothing.

    Args:
        value: Any value to test.

    Returns:
        True if value is nothing, False otherwise.
    """
    return value is None


def with_default(value: Optional[T], fallback: T) -> T:
    """Return *value* unless it is nothing, in which case return *fallback*.

    Args:
        value:    The value to test; may be nothing.
        fallback: Returned when *value* is nothing.

    Returns:
        *value* if it is not nothing, otherwise *fallback*.
    """
    return fallback if value is None else value
