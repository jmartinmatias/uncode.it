"""
option — Null-safe Optional Values

Eliminates null pointer exceptions by encoding "nothing" as a first-class value type.
An option is either Some(value) or Nothing (represents absence).

Uses Python's structural pattern matching (3.10+) with dataclasses for an idiomatic
implementation that feels natural in Python while encoding the option monad.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Generic, TypeVar, Union, Optional

T = TypeVar("T")
U = TypeVar("U")
R = TypeVar("R")


@dataclass(frozen=True)
class Some(Generic[T]):
    """Represents an option containing a value."""
    value: T

    def __repr__(self) -> str:
        return f"Some({self.value!r})"


@dataclass(frozen=True)
class Nothing:
    """Represents an absent value."""

    def __repr__(self) -> str:
        return "Nothing"


# The Option type alias
Option = Union[Some[T], Nothing]

# Singleton for Nothing (all Nothing instances are equal)
NOTHING = Nothing()


def some(value: T) -> Some[T]:
    """
    Create an option containing a value.

    Args:
        value: Any value, including None

    Returns:
        Some wrapping the value

    Example:
        >>> some(42)
        Some(42)
        >>> some(None)
        Some(None)
    """
    return Some(value)


def nothing() -> Nothing:
    """
    Create an empty option (no value).

    Returns:
        Nothing instance

    Example:
        >>> nothing()
        Nothing
    """
    return NOTHING


# Alias for spec compatibility
def none() -> Nothing:
    """Alias for nothing(). Create an empty option."""
    return NOTHING


def is_some(opt: Option) -> bool:
    """
    Check if option contains a value.

    Args:
        opt: An option value

    Returns:
        True if Some, False if Nothing

    Example:
        >>> is_some(some(42))
        True
        >>> is_some(nothing())
        False
    """
    return isinstance(opt, Some)


def is_nothing(opt: Option) -> bool:
    """
    Check if option is empty.

    Args:
        opt: An option value

    Returns:
        True if Nothing, False if Some

    Example:
        >>> is_nothing(nothing())
        True
        >>> is_nothing(some(42))
        False
    """
    return isinstance(opt, Nothing)


# Alias for spec compatibility
is_none = is_nothing


def unwrap(opt: Option[T]) -> T:
    """
    Extract the value from the option.

    Args:
        opt: An option value

    Returns:
        The contained value if Some

    Raises:
        ValueError: If the option is Nothing

    Example:
        >>> unwrap(some(42))
        42
        >>> unwrap(nothing())  # raises ValueError
    """
    match opt:
        case Some(value=v):
            return v
        case Nothing():
            raise ValueError("Called unwrap on Nothing")


def unwrap_or(opt: Option[T], default: T) -> T:
    """
    Extract value or return default if Nothing.

    Args:
        opt: An option value
        default: Value to return if Nothing

    Returns:
        The contained value if Some, else default

    Example:
        >>> unwrap_or(some(42), 0)
        42
        >>> unwrap_or(nothing(), 0)
        0
    """
    match opt:
        case Some(value=v):
            return v
        case Nothing():
            return default


def map(opt: Option[T], fn: Callable[[T], U]) -> Option[U]:
    """
    Apply function to inner value if present.

    Args:
        opt: An option value
        fn: Function to apply to the contained value

    Returns:
        Some(fn(value)) if Some, else Nothing

    Example:
        >>> map(some(5), lambda x: x * 2)
        Some(10)
        >>> map(nothing(), lambda x: x * 2)
        Nothing
    """
    match opt:
        case Some(value=v):
            return Some(fn(v))
        case Nothing():
            return NOTHING


def flat_map(opt: Option[T], fn: Callable[[T], Option[U]]) -> Option[U]:
    """
    Apply function that returns option, flatten result.

    Args:
        opt: An option value
        fn: Function that takes a value and returns an option

    Returns:
        fn(value) if Some, else Nothing

    Example:
        >>> flat_map(some(5), lambda x: some(x * 2))
        Some(10)
        >>> flat_map(some(5), lambda x: nothing())
        Nothing
        >>> flat_map(nothing(), lambda x: some(x))
        Nothing
    """
    match opt:
        case Some(value=v):
            return fn(v)
        case Nothing():
            return NOTHING


# Alias
bind = flat_map


def filter(opt: Option[T], predicate: Callable[[T], bool]) -> Option[T]:
    """
    Keep value if predicate is true, else Nothing.

    Args:
        opt: An option value
        predicate: Function that tests the contained value

    Returns:
        opt if Some and predicate(value), else Nothing

    Example:
        >>> filter(some(5), lambda x: x > 3)
        Some(5)
        >>> filter(some(2), lambda x: x > 3)
        Nothing
        >>> filter(nothing(), lambda x: x > 3)
        Nothing
    """
    match opt:
        case Some(value=v):
            return opt if predicate(v) else NOTHING
        case Nothing():
            return NOTHING


def fold(opt: Option[T], when_nothing: Callable[[], R], when_some: Callable[[T], R]) -> R:
    """
    Extract value using function for each case (case expression).

    Args:
        opt: An option value
        when_nothing: Callable invoked when option is Nothing
        when_some: Callable invoked with value when option is Some

    Returns:
        Result of the appropriate handler

    Example:
        >>> fold(some(5), lambda: "empty", lambda x: f"value: {x}")
        'value: 5'
        >>> fold(nothing(), lambda: "empty", lambda x: f"value: {x}")
        'empty'
    """
    match opt:
        case Some(value=v):
            return when_some(v)
        case Nothing():
            return when_nothing()


def equals(
    opt1: Option[T],
    opt2: Option[T],
    eq_fn: Optional[Callable[[T, T], bool]] = None,
) -> bool:
    """
    Compare two options for equality.

    Args:
        opt1: First option
        opt2: Second option
        eq_fn: Optional custom equality function. Defaults to ==

    Returns:
        True if both are Nothing, or both are Some with equal values

    Example:
        >>> equals(some(5), some(5))
        True
        >>> equals(some(5), some(6))
        False
        >>> equals(nothing(), nothing())
        True
        >>> equals(some(5), nothing())
        False
    """
    compare = eq_fn or (lambda a, b: a == b)

    match (opt1, opt2):
        case (Nothing(), Nothing()):
            return True
        case (Some(value=a), Some(value=b)):
            return compare(a, b)
        case _:
            return False


def from_nullable(value: Optional[T]) -> Option[T]:
    """
    Convert a nullable value to an option.

    Args:
        value: A potentially None value

    Returns:
        Nothing if None, else Some(value)

    Example:
        >>> from_nullable(42)
        Some(42)
        >>> from_nullable(None)
        Nothing
    """
    return NOTHING if value is None else Some(value)


def to_nullable(opt: Option[T]) -> Optional[T]:
    """
    Convert an option to a nullable value.

    Args:
        opt: An option value

    Returns:
        The contained value if Some, else None

    Example:
        >>> to_nullable(some(42))
        42
        >>> to_nullable(nothing())
        None
    """
    match opt:
        case Some(value=v):
            return v
        case Nothing():
            return None


__all__ = [
    "Some",
    "Nothing",
    "Option",
    "NOTHING",
    "some",
    "nothing",
    "none",
    "is_some",
    "is_nothing",
    "is_none",
    "unwrap",
    "unwrap_or",
    "map",
    "flat_map",
    "bind",
    "filter",
    "fold",
    "equals",
    "from_nullable",
    "to_nullable",
]
