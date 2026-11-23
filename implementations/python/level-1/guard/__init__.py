"""guard -- Precondition validation primitive.

Validates input against a list of conditions and collects **all** errors
(does not short-circuit).  Returns a ``GuardResult`` indicating success or
failure.

Exports:
    guard(conditions)
    guard_async(conditions)
    GuardCondition
    GuardResult
    guard_not_none, guard_type, guard_range, guard_length  (convenience)
"""

from __future__ import annotations

import asyncio
import inspect
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, TypeVar, Union

__all__ = [
    "GuardCondition",
    "GuardResult",
    "guard",
    "guard_async",
    "guard_not_none",
    "guard_type",
    "guard_range",
    "guard_length",
]

T = TypeVar("T")


# -- data types --------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class GuardCondition:
    """A single guard condition.

    Attributes:
        check: Predicate that validates the input.
        message: Error message when check fails.
    """

    check: Callable[[Any], bool]
    message: str


@dataclass(frozen=True, slots=True)
class GuardResult:
    """Result of guard validation.

    Attributes:
        ok: True if all conditions passed.
        value: Original input (present when ``ok`` is True).
        errors: Tuple of error messages (present when ``ok`` is False).
    """

    ok: bool
    value: Any = None
    errors: tuple[str, ...] = ()


# -- helpers -----------------------------------------------------------------

def _normalize(
    conditions: list[Union[GuardCondition, dict[str, Any]]],
) -> list[GuardCondition]:
    """Accept both ``GuardCondition`` and dict forms."""
    return [
        GuardCondition(c["check"], c["message"]) if isinstance(c, dict) else c
        for c in conditions
    ]


# -- guard -------------------------------------------------------------------

def guard(
    conditions: list[Union[GuardCondition, dict[str, Any]]],
) -> Callable[[T], GuardResult]:
    """Create a validator that checks *all* conditions (no short-circuit).

    Args:
        conditions: List of ``GuardCondition`` or dicts with
                    ``check`` and ``message`` keys.

    Returns:
        A pure function returning ``GuardResult``.
    """
    checks = _normalize(conditions)

    def _validate(input_value: T) -> GuardResult:
        errors: list[str] = []
        for cond in checks:
            try:
                if not cond.check(input_value):
                    errors.append(cond.message)
            except Exception as exc:
                errors.append(f"{cond.message} (check failed: {exc})")
        if errors:
            return GuardResult(ok=False, errors=tuple(errors))
        return GuardResult(ok=True, value=input_value)

    return _validate


# -- guard_async -------------------------------------------------------------

def guard_async(
    conditions: list[Union[GuardCondition, dict[str, Any]]],
) -> Callable[[T], Awaitable[GuardResult]]:
    """Async variant of ``guard`` supporting async check functions.

    Args:
        conditions: List of conditions (checks may be sync or async).

    Returns:
        An async validator function.
    """
    checks = _normalize(conditions)

    async def _validate(input_value: T) -> GuardResult:
        errors: list[str] = []
        for cond in checks:
            try:
                # Await whatever comes back if it can be awaited. Asking "is check a coroutine
                # function?" misses a plain function that returns a coroutine (lambda x: ok(x)):
                # the un-run coroutine counts as true, so that check always passed.
                result = cond.check(input_value)
                if inspect.isawaitable(result):
                    result = await result
                if not result:
                    errors.append(cond.message)
            except Exception as exc:
                errors.append(f"{cond.message} (check failed: {exc})")
        if errors:
            return GuardResult(ok=False, errors=tuple(errors))
        return GuardResult(ok=True, value=input_value)

    return _validate


# -- convenience factories ---------------------------------------------------

def guard_not_none(message: str = "Value must not be None") -> GuardCondition:
    """Condition: value is not None."""
    return GuardCondition(lambda x: x is not None, message)


def guard_type(expected_type: type, message: str | None = None) -> GuardCondition:
    """Condition: value is an instance of *expected_type*."""
    msg = message or f"Value must be of type {expected_type.__name__}"
    return GuardCondition(lambda x: isinstance(x, expected_type), msg)


def guard_range(
    min_val: float | None = None,
    max_val: float | None = None,
    message: str | None = None,
) -> GuardCondition:
    """Condition: numeric value within [min_val, max_val]."""
    if message is None:
        if min_val is not None and max_val is not None:
            message = f"Value must be between {min_val} and {max_val}"
        elif min_val is not None:
            message = f"Value must be at least {min_val}"
        elif max_val is not None:
            message = f"Value must be at most {max_val}"
        else:
            message = "Value must be within valid range"

    def _check(x: Any) -> bool:
        if min_val is not None and x < min_val:
            return False
        if max_val is not None and x > max_val:
            return False
        return True

    return GuardCondition(_check, message)


def guard_length(
    min_len: int | None = None,
    max_len: int | None = None,
    message: str | None = None,
) -> GuardCondition:
    """Condition: ``len(value)`` within [min_len, max_len]."""
    if message is None:
        if min_len is not None and max_len is not None:
            message = f"Length must be between {min_len} and {max_len}"
        elif min_len is not None:
            message = f"Length must be at least {min_len}"
        elif max_len is not None:
            message = f"Length must be at most {max_len}"
        else:
            message = "Length must be within valid range"

    def _check(x: Any) -> bool:
        try:
            length = len(x)
        except TypeError:
            return False
        if min_len is not None and length < min_len:
            return False
        if max_len is not None and length > max_len:
            return False
        return True

    return GuardCondition(_check, message)
