"""
validator — Composable Validation Chains

Composable validators that return ``Result<value, error>``, enabling
declarative validation pipelines with proper error handling.

Validators are pure functions ``T -> Result[T, str]`` that compose via
``and_validators``, ``or_validators``, and ``map_validator``.
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import inspect
import re
import sys
from dataclasses import dataclass
from functools import wraps
from typing import (
    Any, Awaitable, Callable, List, Optional, Tuple, TypeVar, Union,
)

T = TypeVar('T')
E = TypeVar('E')
U = TypeVar('U')

# ── Import L2 Result ─────────────────────────────────────────────────────

def _load_l2_result():
    _root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
    _result_path = os.path.join(_root, 'implementations', 'python', 'level-2', 'result', '__init__.py')
    mod_name = 'result_l2_for_validator'
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, _result_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod


_result_mod = _load_l2_result()
_BaseOk = _result_mod.Ok
_BaseErr = _result_mod.Err
Result = _result_mod.Result


@dataclass(frozen=True)
class Ok(_BaseOk):
    """Success result with method interface."""
    def is_ok(self) -> bool:
        return True
    def is_err(self) -> bool:
        return False
    def unwrap(self) -> Any:
        return self.value
    def unwrap_err(self) -> Any:
        raise ValueError("Called unwrap_err on Ok result")


@dataclass(frozen=True)
class Err(_BaseErr):
    """Error result with method interface."""
    def is_ok(self) -> bool:
        return False
    def is_err(self) -> bool:
        return True
    def unwrap(self) -> Any:
        raise ValueError(f"Called unwrap on Err result: {self.error}")
    def unwrap_err(self) -> Any:
        return self.error


# Type aliases
ValidationResult = Union[Ok, Err]
ValidatorFn = Callable[[Any], ValidationResult]
AsyncValidatorFn = Callable[[Any], Awaitable[ValidationResult]]
Predicate = Callable[[Any], bool]


class ValidationError(Exception):
    """Raised when validation fails."""


# ── Core API ─────────────────────────────────────────────────────────────

def validator(predicate: Predicate, error_msg: str) -> ValidatorFn:
    """Create a validator from a predicate.

    Args:
        predicate: Returns ``True`` for valid values.
        error_msg: Message returned on failure.

    Returns:
        A pure function ``T -> Result[T, str]``.

    Example:
        >>> is_positive = validator(lambda x: x > 0, "must be positive")
        >>> is_positive(5).is_ok()
        True
    """
    def _validate(value: Any) -> ValidationResult:
        passed = predicate(value)
        if inspect.isawaitable(passed):
            # Un-run async work is always "truthy", so an async check would pass everything.
            if inspect.iscoroutine(passed):
                passed.close()
            raise TypeError("validator: the check returned an awaitable; use async_validator for async checks")
        if passed:
            return Ok(value)
        # The message may depend on the value: pass a function instead of a text.
        return Err(error_msg(value) if callable(error_msg) else error_msg)
    return _validate


def validate(value: Any, *validators: ValidatorFn) -> ValidationResult:
    """Apply *validators* with short-circuit on first error.

    Args:
        value: Value to validate.
        validators: Validator functions to apply in order.

    Returns:
        ``Ok(value)`` if all pass, ``Err(msg)`` on first failure.
    """
    current = value
    for v in validators:
        result = v(current)
        if result.is_err():
            return result
        current = result.unwrap()
    return Ok(current)


def and_validators(*validators: ValidatorFn) -> ValidatorFn:
    """Combine validators — all must pass (short-circuit on first error).

    Example:
        >>> combined = and_validators(min_length(3), max_length(10))
        >>> combined("hello").is_ok()
        True
    """
    def _combined(value: Any) -> ValidationResult:
        return validate(value, *validators)
    return _combined


def or_validators(*validators: ValidatorFn) -> ValidatorFn:
    """Combine validators — any one must pass.

    Returns ``Ok`` on the first passing validator, ``Err`` if all fail.
    """
    def _combined(value: Any) -> ValidationResult:
        if not validators:
            return Err("No validators provided")
        errors: List[str] = []
        for v in validators:
            result = v(value)
            if result.is_ok():
                return result
            errors.append(result.unwrap_err())
        msg = " and ".join(errors) if len(errors) > 1 else errors[0]
        return Err(f"All validators failed: {msg}")
    return _combined


def map_validator(
    validator_fn: ValidatorFn,
    transform_fn: Callable[[Any], Any],
) -> ValidatorFn:
    """Transform the value if validation succeeds.

    Example:
        >>> parse = map_validator(
        ...     validator(lambda s: s.isdigit(), "not numeric"),
        ...     int,
        ... )
        >>> parse("42").unwrap()
        42
    """
    def _mapped(value: Any) -> ValidationResult:
        result = validator_fn(value)
        if result.is_ok():
            return Ok(transform_fn(result.unwrap()))
        return Err(result.unwrap_err())
    return _mapped


# ── Async validators ─────────────────────────────────────────────────────

def async_validator(
    async_predicate: Callable[[Any], Awaitable[bool]],
    error_msg: str,
) -> AsyncValidatorFn:
    """Create an async validator from an async predicate.

    Example:
        >>> check = async_validator(check_db, "not found")
    """
    async def _validate(value: Any) -> ValidationResult:
        try:
            return Ok(value) if await async_predicate(value) else Err(error_msg)
        except Exception as exc:
            return Err(f"Validation error: {exc}")
    return _validate


async def validate_async(value: Any, *validators: AsyncValidatorFn) -> ValidationResult:
    """Apply async validators with short-circuit on first error."""
    current = value
    for v in validators:
        result = await v(current)
        if result.is_err():
            return result
        current = result.unwrap()
    return Ok(current)


def validate_all_errors(value: Any, *validators: ValidatorFn) -> ValidationResult:
    """Apply all validators, collecting every error instead of short-circuiting.

    Returns:
        ``Ok(value)`` if all pass, ``Err("msg1; msg2; ...")`` if any fail.
    """
    errors: List[str] = []
    current = value
    for v in validators:
        result = v(current)
        if result.is_err():
            errors.append(result.unwrap_err())
        else:
            current = result.unwrap()

    if errors:
        return Err("; ".join(errors))
    return Ok(current)


def validate_all(value: Any, *validators: ValidatorFn) -> ValidationResult:
    """Run every validator on the value, whatever the others said, and give every message.

    Returns ``Ok(value)`` if all pass, else ``Err([message, ...])``: one message per failing
    validator, in order. Each validator sees the value as it was given. This is the
    collect-all mode; ``validate`` is the stop-at-first mode. They never disagree on pass
    or fail, and the first message here is the one ``validate`` gives.

    (``validate_all_errors`` is the older form that joins the messages into one text.)
    """
    errors: List[Any] = []
    for v in validators:
        result = v(value)
        if result.is_err():
            errors.append(result.unwrap_err())
    return Err(errors) if errors else Ok(value)


# ── Common validators ────────────────────────────────────────────────────

def min_length(min_len: int) -> ValidatorFn:
    """Validate minimum string length."""
    return validator(lambda s: len(s) >= min_len, f"must be at least {min_len} characters")


def max_length(max_len: int) -> ValidatorFn:
    """Validate maximum string length."""
    return validator(lambda s: len(s) <= max_len, f"must be at most {max_len} characters")


def is_positive() -> ValidatorFn:
    """Validate that the number is positive."""
    return validator(lambda x: x > 0, "must be positive")


def is_non_empty() -> ValidatorFn:
    """Validate that the string is non-empty after stripping whitespace."""
    return validator(lambda s: bool(s.strip()), "must not be empty")


def matches_pattern(pattern: str) -> ValidatorFn:
    """Validate that the string matches a regex pattern."""
    compiled = re.compile(pattern)
    return validator(lambda s: bool(compiled.match(s)), f"must match pattern: {pattern}")


# Aliases
and_ = and_validators
or_ = or_validators
map_ = map_validator

__all__ = [
    'Result', 'Ok', 'Err', 'ValidationResult', 'ValidatorFn', 'AsyncValidatorFn',
    'ValidationError',
    'validator', 'validate', 'and_validators', 'or_validators', 'map_validator',
    'async_validator', 'validate_async', 'validate_all_errors', 'validate_all',
    'min_length', 'max_length', 'is_positive', 'is_non_empty', 'matches_pattern',
    'and_', 'or_', 'map_',
]
