"""
Guard precondition validation primitive.

Validates input against a set of conditions before allowing execution.
The gatekeeper pattern for input validation with comprehensive error collection.
"""

from typing import TypeVar, Callable, List, Dict, Any, Union, NamedTuple, Awaitable
import asyncio

T = TypeVar('T')


class GuardCondition(NamedTuple):
    """
    A single guard condition.
    
    Attributes:
        check: Function that validates the input
        message: Error message when check fails
    """
    check: Callable[[Any], bool]
    message: str


class GuardResult(NamedTuple):
    """
    Result of guard validation.
    
    Attributes:
        ok: True if all conditions passed, False otherwise
        value: Original input value (present when ok=True)
        errors: List of error messages (present when ok=False)
    """
    ok: bool
    value: Any = None
    errors: List[str] = []


def guard(conditions: List[Union[GuardCondition, Dict[str, Union[Callable, str]]]]) -> Callable[[T], GuardResult]:
    """
    Create a guard function that validates input against conditions.

    Evaluates ALL conditions and collects all error messages before returning.
    Does not short-circuit on first failure.

    Args:
        conditions: List of GuardCondition objects or dicts with 'check' and 'message' keys

    Returns:
        Function that validates input and returns GuardResult

    Example:
        >>> conditions = [
        ...     GuardCondition(lambda x: x > 0, "Must be positive"),
        ...     GuardCondition(lambda x: x < 100, "Must be less than 100"),
        ...     GuardCondition(lambda x: isinstance(x, int), "Must be integer")
        ... ]
        >>> validator = guard(conditions)
        >>> result = validator(50)
        >>> result.ok
        True
        >>> result.value
        50
        >>> result = validator(-5)
        >>> result.ok
        False
        >>> result.errors
        ['Must be positive']
    """
    # Convert dict conditions to GuardCondition objects
    normalized_conditions = []
    for condition in conditions:
        if isinstance(condition, dict):
            normalized_conditions.append(
                GuardCondition(condition['check'], condition['message'])
            )
        else:
            normalized_conditions.append(condition)
    
    def validator(input_value: T) -> GuardResult:
        errors = []
        
        # Evaluate ALL conditions, collecting errors
        for condition in normalized_conditions:
            try:
                if not condition.check(input_value):
                    errors.append(condition.message)
            except Exception as e:
                # If check function raises exception, treat as failure
                errors.append(f"{condition.message} (check failed: {str(e)})")
        
        if errors:
            return GuardResult(ok=False, errors=errors)
        else:
            return GuardResult(ok=True, value=input_value)
    
    return validator


def guard_async(conditions: List[Union[GuardCondition, Dict[str, Union[Callable, str]]]]) -> Callable[[T], Awaitable[GuardResult]]:
    """
    Async version of guard for async validation functions.

    Args:
        conditions: List of GuardCondition objects or dicts (checks can be async)

    Returns:
        Async function that validates input and returns GuardResult

    Example:
        >>> async def is_unique_in_db(value):
        ...     await asyncio.sleep(0.001)  # simulate DB check
        ...     return value not in ['existing1', 'existing2']
        >>> conditions = [
        ...     GuardCondition(lambda x: len(x) > 3, "Must be longer than 3 chars"),
        ...     GuardCondition(is_unique_in_db, "Must be unique")
        ... ]
        >>> validator = await guard_async(conditions)
        >>> result = await validator("newuser")
        >>> result.ok
        True
    """
    # Convert dict conditions to GuardCondition objects
    normalized_conditions = []
    for condition in conditions:
        if isinstance(condition, dict):
            normalized_conditions.append(
                GuardCondition(condition['check'], condition['message'])
            )
        else:
            normalized_conditions.append(condition)
    
    async def validator(input_value: T) -> GuardResult:
        errors = []
        
        # Evaluate ALL conditions, collecting errors
        for condition in normalized_conditions:
            try:
                if asyncio.iscoroutinefunction(condition.check):
                    result = await condition.check(input_value)
                else:
                    result = condition.check(input_value)
                
                if not result:
                    errors.append(condition.message)
            except Exception as e:
                # If check function raises exception, treat as failure
                errors.append(f"{condition.message} (check failed: {str(e)})")
        
        if errors:
            return GuardResult(ok=False, errors=errors)
        else:
            return GuardResult(ok=True, value=input_value)
    
    return validator


# Convenience functions for common validation patterns
def guard_not_none(message: str = "Value must not be None") -> GuardCondition:
    """Create condition to check value is not None."""
    return GuardCondition(lambda x: x is not None, message)


def guard_type(expected_type: type, message: str = None) -> GuardCondition:
    """Create condition to check value is of expected type."""
    if message is None:
        message = f"Value must be of type {expected_type.__name__}"
    return GuardCondition(lambda x: isinstance(x, expected_type), message)


def guard_range(min_val: float = None, max_val: float = None, message: str = None) -> GuardCondition:
    """Create condition to check value is within range."""
    if message is None:
        if min_val is not None and max_val is not None:
            message = f"Value must be between {min_val} and {max_val}"
        elif min_val is not None:
            message = f"Value must be at least {min_val}"
        elif max_val is not None:
            message = f"Value must be at most {max_val}"
        else:
            message = "Value must be within valid range"
    
    def check(x):
        if min_val is not None and x < min_val:
            return False
        if max_val is not None and x > max_val:
            return False
        return True
    
    return GuardCondition(check, message)


def guard_length(min_len: int = None, max_len: int = None, message: str = None) -> GuardCondition:
    """Create condition to check length of value."""
    if message is None:
        if min_len is not None and max_len is not None:
            message = f"Length must be between {min_len} and {max_len}"
        elif min_len is not None:
            message = f"Length must be at least {min_len}"
        elif max_len is not None:
            message = f"Length must be at most {max_len}"
        else:
            message = "Length must be within valid range"
    
    def check(x):
        try:
            length = len(x)
            if min_len is not None and length < min_len:
                return False
            if max_len is not None and length > max_len:
                return False
            return True
        except TypeError:
            return False  # Object has no length
    
    return GuardCondition(check, message)


__all__ = [
    'GuardCondition', 
    'GuardResult', 
    'guard', 
    'guard_async',
    'guard_not_none',
    'guard_type', 
    'guard_range',
    'guard_length'
]