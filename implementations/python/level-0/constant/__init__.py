"""
constant — Level 0 Primitive

Creates a function that always returns the same value, ignoring its input.
"""

from typing import Any, Callable, TypeVar

__all__ = ["constant"]

T = TypeVar("T")


def constant(value: T) -> Callable[..., T]:
    """Return a function that always returns *value*, ignoring all arguments.

    Args:
        value: The fixed value to capture.

    Returns:
        A callable that accepts any arguments and always returns *value*
        as the exact same reference.
    """
    def _constant(*args: Any, **kwargs: Any) -> T:
        return value

    return _constant
