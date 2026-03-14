"""
validator — Composable Validation Chains

Provides composable validators that return Result<value, error>, enabling
declarative validation pipelines with proper error handling.
"""

from typing import (
    Callable, TypeVar, Generic, Union, Any, Awaitable,
    List, Dict, Optional, Tuple
)
from functools import wraps
import asyncio
import sys
import os
import importlib.util
from dataclasses import dataclass

T = TypeVar('T')
E = TypeVar('E')
U = TypeVar('U')

# Import base Ok/Err from L2 result, extending with method interface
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
    """Success result with method interface for validation."""
    def is_ok(self) -> bool:
        return True
    def is_err(self) -> bool:
        return False
    def unwrap(self):
        return self.value
    def unwrap_err(self):
        raise ValueError("Called unwrap_err on Ok result")

@dataclass(frozen=True)
class Err(_BaseErr):
    """Error result with method interface for validation."""
    def is_ok(self) -> bool:
        return False
    def is_err(self) -> bool:
        return True
    def unwrap(self):
        raise ValueError(f"Called unwrap on Err result: {self.error}")
    def unwrap_err(self):
        return self.error

# Type aliases for cleaner signatures
ValidationResult = Result[T, str]
ValidatorFn = Callable[[T], ValidationResult[T]]
AsyncValidatorFn = Callable[[T], Awaitable[ValidationResult[T]]]
Predicate = Callable[[T], bool]

class ValidationError(Exception):
    """Exception raised when validation fails."""
    pass

def validator(predicate: Predicate[T], error_msg: str) -> ValidatorFn[T]:
    """
    Create validator from predicate function.
    
    Args:
        predicate: Function that returns True for valid values
        error_msg: Error message to return on validation failure
        
    Returns:
        Validator function that returns Result[T, str]
        
    Example:
        >>> is_positive = validator(lambda x: x > 0, "must be positive")
        >>> result = is_positive(5)
        >>> result.is_ok()
        True
    """
    def validate_fn(value: T) -> ValidationResult[T]:
        if predicate(value):
            return Ok(value)
        return Err(error_msg)
    return validate_fn

def validate(value: T, *validators: ValidatorFn[T]) -> ValidationResult[T]:
    """
    Apply multiple validators with short-circuit on first error.
    
    Args:
        value: Value to validate
        validators: Validator functions to apply
        
    Returns:
        Ok(value) if all validators pass, Err(message) on first failure
        
    Example:
        >>> result = validate(5, is_positive, is_even)
        >>> result.is_ok()  # True if 5 is positive and even
    """
    current_value = value
    for validator_fn in validators:
        result = validator_fn(current_value)
        if result.is_err():
            return result
        current_value = result.unwrap()
    return Ok(current_value)

def and_validators(*validators: ValidatorFn[T]) -> ValidatorFn[T]:
    """
    Combine validators where all must pass.
    
    Args:
        validators: Validator functions to combine
        
    Returns:
        Combined validator that passes only if all validators pass
        
    Example:
        >>> combined = and_validators(min_length(3), max_length(10))
        >>> result = combined("hello")
    """
    def combined_validator(value: T) -> ValidationResult[T]:
        return validate(value, *validators)
    return combined_validator

def or_validators(*validators: ValidatorFn[T]) -> ValidatorFn[T]:
    """
    Combine validators where any one must pass.
    
    Args:
        validators: Validator functions to combine
        
    Returns:
        Combined validator that passes if any validator passes
        
    Example:
        >>> combined = or_validators(is_email, is_phone_number)
        >>> result = combined("test@example.com")
    """
    def combined_validator(value: T) -> ValidationResult[T]:
        if not validators:
            return Err("No validators provided")
        
        errors = []
        for validator_fn in validators:
            result = validator_fn(value)
            if result.is_ok():
                return result
            errors.append(result.unwrap_err())
        
        error_msg = " and ".join(errors) if len(errors) > 1 else errors[0]
        return Err(f"All validators failed: {error_msg}")
    
    return combined_validator

def map_validator(validator_fn: ValidatorFn[T], transform_fn: Callable[[T], U]) -> ValidatorFn[T]:
    """
    Transform value if validation succeeds.
    
    Args:
        validator_fn: Validator to apply first
        transform_fn: Function to transform the value if validation passes
        
    Returns:
        Validator that applies transformation after successful validation
        
    Example:
        >>> parse_and_validate = map_validator(is_numeric_string, int)
        >>> result = parse_and_validate("42")  # Returns Ok(42)
    """
    def mapped_validator(value: T) -> ValidationResult[U]:
        result = validator_fn(value)
        if result.is_ok():
            transformed = transform_fn(result.unwrap())
            return Ok(transformed)
        return Err(result.unwrap_err())
    
    return mapped_validator

def async_validator(async_predicate: Callable[[T], Awaitable[bool]], 
                   error_msg: str) -> AsyncValidatorFn[T]:
    """
    Create async validator from async predicate.
    
    Args:
        async_predicate: Async function that returns True for valid values
        error_msg: Error message to return on validation failure
        
    Returns:
        Async validator function
        
    Example:
        >>> async def email_exists(email):
        ...     # Check database
        ...     return await db.check_email(email)
        >>> check_email = async_validator(email_exists, "email not found")
    """
    async def validate_async(value: T) -> ValidationResult[T]:
        try:
            is_valid = await async_predicate(value)
            if is_valid:
                return Ok(value)
            return Err(error_msg)
        except Exception as e:
            return Err(f"Validation error: {str(e)}")
    
    return validate_async

async def validate_async(value: T, *validators: AsyncValidatorFn[T]) -> ValidationResult[T]:
    """
    Apply multiple async validators with short-circuit on first error.
    
    Args:
        value: Value to validate
        validators: Async validator functions to apply
        
    Returns:
        Ok(value) if all validators pass, Err(message) on first failure
    """
    current_value = value
    for validator_fn in validators:
        result = await validator_fn(current_value)
        if result.is_err():
            return result
        current_value = result.unwrap()
    return Ok(current_value)

def validate_all_errors(value: T, *validators: ValidatorFn[T]) -> ValidationResult[T]:
    """
    Apply all validators and collect all errors instead of short-circuiting.
    
    Args:
        value: Value to validate
        validators: Validator functions to apply
        
    Returns:
        Ok(value) if all pass, Err(concatenated_errors) if any fail
    """
    errors = []
    current_value = value
    
    for validator_fn in validators:
        result = validator_fn(current_value)
        if result.is_err():
            errors.append(result.unwrap_err())
        else:
            current_value = result.unwrap()
    
    if errors:
        combined_errors = "; ".join(errors)
        return Err(combined_errors)
    
    return Ok(current_value)

# Common validators for convenience
def min_length(min_len: int) -> ValidatorFn[str]:
    """Create validator for minimum string length."""
    return validator(
        lambda s: len(s) >= min_len,
        f"must be at least {min_len} characters"
    )

def max_length(max_len: int) -> ValidatorFn[str]:
    """Create validator for maximum string length."""
    return validator(
        lambda s: len(s) <= max_len,
        f"must be at most {max_len} characters"
    )

def is_positive() -> ValidatorFn[Union[int, float]]:
    """Create validator for positive numbers."""
    return validator(lambda x: x > 0, "must be positive")

def is_non_empty() -> ValidatorFn[str]:
    """Create validator for non-empty strings."""
    return validator(lambda s: bool(s.strip()), "must not be empty")

def matches_pattern(pattern: str) -> ValidatorFn[str]:
    """Create validator for regex pattern matching."""
    import re
    compiled_pattern = re.compile(pattern)
    return validator(
        lambda s: bool(compiled_pattern.match(s)),
        f"must match pattern: {pattern}"
    )

# Convenience aliases following common naming patterns
and_ = and_validators
or_ = or_validators
map_ = map_validator

__all__ = [
    'Result', 'Ok', 'Err', 'ValidationResult', 'ValidatorFn', 'AsyncValidatorFn',
    'ValidationError',
    'validator', 'validate', 'and_validators', 'or_validators', 'map_validator',
    'async_validator', 'validate_async', 'validate_all_errors',
    'min_length', 'max_length', 'is_positive', 'is_non_empty', 'matches_pattern',
    'and_', 'or_', 'map_'
]