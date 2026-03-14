"""apply — Function application primitives.

The most fundamental operation: give a value to a function.

apply(fn, value) → fn(value)
applyTo(value) → function(fn) → fn(value)     // flipped: value first, then function
applyAll(fn, values) → fn(v1, v2, ..., vN)    // spread application
applyLater(fn, value) → () → fn(value)        // deferred application / thunk
"""

from __future__ import annotations

from typing import Callable, Any, TypeVar, Sequence

__all__ = ["apply", "apply_to", "apply_all", "apply_later"]

T = TypeVar("T")
R = TypeVar("R")


def apply(fn: Callable[[T], R], value: T) -> R:
    """Apply a function to a value.

    This is the fundamental operation of function application made explicit.
    apply(fn, x) is equivalent to fn(x).

    Args:
        fn: Function to apply.
        value: Value to pass to the function.

    Returns:
        Result of applying fn to value.

    Examples:
        >>> apply(str.upper, "hello")
        'HELLO'
        >>> apply(lambda x: x * 2, 5)
        10
    """
    return fn(value)


def apply_to(value: T) -> Callable[[Callable[[T], R]], R]:
    """Flip apply: value first, then function.

    Returns a function that applies any given function to the bound value.
    Useful for applying many functions to one value.

    Args:
        value: Value to be applied to functions.

    Returns:
        Function that takes a function and applies it to the bound value.

    Examples:
        >>> applier = apply_to(5)
        >>> applier(str)
        '5'
        >>> applier(lambda x: x * 2)
        10
    """
    def applier(fn: Callable[[T], R]) -> R:
        return apply(fn, value)
    return applier


def apply_all(fn: Callable[..., R], values: Sequence[Any]) -> R:
    """Apply a function to multiple arguments via spread.

    Takes a function and a sequence of values, spreads the values as
    separate arguments to the function.

    Args:
        fn: Function to apply.
        values: Sequence of values to spread as arguments.

    Returns:
        Result of applying fn to all values as separate arguments.

    Examples:
        >>> apply_all(max, [1, 5, 3])
        5
        >>> apply_all(lambda a, b, c: a + b + c, [1, 2, 3])
        6
    """
    return fn(*values)


def apply_later(fn: Callable[[T], R], value: T) -> Callable[[], R]:
    """Create a deferred application (thunk).

    Returns a function that, when called with no arguments, applies
    fn to value. Useful for lazy evaluation.

    Args:
        fn: Function to apply later.
        value: Value to pass to the function later.

    Returns:
        Thunk function that applies fn to value when called.

    Examples:
        >>> thunk = apply_later(str.upper, "hello")
        >>> thunk()
        'HELLO'
        >>> delayed = apply_later(lambda x: x / 0, 1)  # No error yet
        >>> # delayed()  # Would raise ZeroDivisionError when called
    """
    def thunk() -> R:
        return apply(fn, value)
    return thunk