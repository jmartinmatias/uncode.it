"""
matcher — Pattern Matching & Case Expressions

Provides readable case expressions for matching on values, types, and predicates
without complex if/else chains, inspired by functional programming pattern matching.

Pattern resolution order:
    1. **Type patterns** — ``isinstance(value, pattern)`` when pattern is a ``type``.
    2. **Compiled regex** — ``pattern.match(str(value))`` for compiled ``re.Pattern``.
    3. **Callable predicates** — ``bool(pattern(value))``, but built-in types
       passed as callables (e.g. ``int``, ``str``) are detected via ``builtins``
       and treated as type patterns to avoid false positives.
    4. **Literal values** — ``value == pattern`` for everything else.

    If a pattern check raises an exception it is silently treated as a non-match.
"""

from typing import (
    Callable, TypeVar, Any, Union, Optional, List, Dict, Tuple, Type,
    Pattern as RePattern
)
from functools import wraps
import re
import builtins
from abc import ABC, abstractmethod
from dataclasses import dataclass

T = TypeVar('T')
U = TypeVar('U')
R = TypeVar('R')

# Type aliases
Handler = Callable[[T], R]
Predicate = Callable[[T], bool]
Pattern = Union[Any, Predicate[Any], Type, RePattern[str]]

class MatchError(Exception):
    """Exception raised when no patterns match and no default is provided."""
    pass

class ExhaustivenessError(Exception):
    """Exception raised when pattern matching is not exhaustive."""
    pass

@dataclass(frozen=True)
class MatchCase:
    """Represents a single case in pattern matching."""
    pattern: Pattern
    handler: Handler
    guard: Optional[Predicate] = None

class PatternMatcher:
    """
    A pattern matcher that provides fluent API for case expressions.
    
    Example:
        >>> result = (match(value)
        ...     .case(1, lambda x: "one")
        ...     .case(2, lambda x: "two")
        ...     .default(lambda x: "other"))
    """
    
    def __init__(self, value: T):
        self._value = value
        self._cases: List[MatchCase] = []
        self._matched = False
        self._result = None
    
    def case(self, pattern: Pattern, handler: Handler[T, R], guard: Optional[Predicate[T]] = None) -> 'PatternMatcher':
        """
        Add a case to the pattern matcher.
        
        Args:
            pattern: Pattern to match against (value, type, predicate, regex)
            handler: Function to call if pattern matches
            guard: Optional additional condition that must be true
            
        Returns:
            Self for method chaining
            
        Example:
            >>> match(5).case(int, lambda x: f"integer: {x}")
        """
        if self._matched:
            return self  # Already found a match, skip remaining cases
        
        case_obj = MatchCase(pattern, handler, guard)
        self._cases.append(case_obj)
        
        if self._matches_pattern(pattern, guard):
            self._matched = True
            self._result = handler(self._value)
        
        return self
    
    def case_when(self, predicate: Predicate[T], handler: Handler[T, R]) -> 'PatternMatcher':
        """
        Add a case that matches when predicate returns True.
        
        Args:
            predicate: Function that returns True for matching values
            handler: Function to call if predicate matches
            
        Returns:
            Self for method chaining
            
        Example:
            >>> match(10).case_when(lambda x: x > 5, lambda x: "big number")
        """
        return self.case(predicate, handler)
    
    def case_type(self, type_class: Type[T], handler: Handler[T, R]) -> 'PatternMatcher':
        """
        Add a case that matches a specific type.
        
        Args:
            type_class: Type to match
            handler: Function to call if type matches
            
        Returns:
            Self for method chaining
            
        Example:
            >>> match("hello").case_type(str, lambda s: s.upper())
        """
        return self.case(type_class, handler)
    
    def case_value(self, value: Any, handler: Handler[T, R]) -> 'PatternMatcher':
        """
        Add a case that matches a specific value.
        
        Args:
            value: Exact value to match
            handler: Function to call if value matches
            
        Returns:
            Self for method chaining
            
        Example:
            >>> match(42).case_value(42, lambda x: "the answer")
        """
        return self.case(value, handler)
    
    def case_regex(self, pattern: str, handler: Handler[Tuple[str, ...], R]) -> 'PatternMatcher':
        """
        Add a case that matches a regex pattern (for strings).
        
        Args:
            pattern: Regex pattern to match
            handler: Function to call with match groups if pattern matches
            
        Returns:
            Self for method chaining
            
        Example:
            >>> match("email@domain.com").case_regex(r'(.+)@(.+)', lambda groups: groups[0])
        """
        if not isinstance(self._value, str):
            return self  # Skip non-string values
        
        compiled_pattern = re.compile(pattern)
        match_obj = compiled_pattern.match(self._value)
        
        if match_obj and not self._matched:
            self._matched = True
            groups = match_obj.groups() if match_obj.groups() else (match_obj.group(0),)
            self._result = handler(groups)
        
        return self
    
    def case_in(self, container: Union[List, Tuple, set, Dict], handler: Handler[T, R]) -> 'PatternMatcher':
        """
        Add a case that matches if value is in container.
        
        Args:
            container: Container to check membership in
            handler: Function to call if value is in container
            
        Returns:
            Self for method chaining
            
        Example:
            >>> match(3).case_in([1, 2, 3], lambda x: "small number")
        """
        return self.case(lambda x: x in container, handler)
    
    def case_range(self, start: Union[int, float], end: Union[int, float], 
                   handler: Handler[T, R], inclusive: bool = True) -> 'PatternMatcher':
        """
        Add a case that matches if value is in numeric range.
        
        Args:
            start: Range start
            end: Range end
            handler: Function to call if value is in range
            inclusive: Whether range includes endpoints
            
        Returns:
            Self for method chaining
            
        Example:
            >>> match(7).case_range(1, 10, lambda x: "single digit")
        """
        if inclusive:
            predicate = lambda x: isinstance(x, (int, float)) and start <= x <= end
        else:
            predicate = lambda x: isinstance(x, (int, float)) and start < x < end
        
        return self.case(predicate, handler)
    
    def default(self, handler: Handler[T, R]) -> R:
        """
        Add default case and execute matching.
        
        Args:
            handler: Function to call if no other patterns match
            
        Returns:
            Result of the matching handler
            
        Example:
            >>> match(value).case(1, lambda x: "one").default(lambda x: "other")
        """
        if self._matched:
            return self._result
        
        return handler(self._value)
    
    def execute(self, exhaustive: bool = False) -> R:
        """
        Execute pattern matching without a default case.
        
        Args:
            exhaustive: If True, raises error when no match found
            
        Returns:
            Result of the matching handler
            
        Raises:
            MatchError: If no pattern matches and exhaustive=True
            
        Example:
            >>> match(1).case(1, lambda x: "one").execute()
        """
        if self._matched:
            return self._result
        
        if exhaustive:
            raise MatchError(f"No pattern matched value: {self._value}")
        
        return None
    
    def _matches_pattern(self, pattern: Pattern, guard: Optional[Predicate] = None) -> bool:
        """Check if the value matches the given pattern."""
        try:
            if isinstance(pattern, type):
                # Pattern is a type (covers built-in types like int, str, etc.)
                matches = isinstance(self._value, pattern)
            elif hasattr(pattern, 'match') and isinstance(pattern, type(re.compile(''))):
                # Pattern is a compiled regex
                matches = bool(pattern.match(str(self._value))) if isinstance(self._value, str) else False
            elif callable(pattern):
                # Check if it's a built-in type passed as callable
                if isinstance(pattern, type) or (hasattr(pattern, '__name__') and getattr(builtins, pattern.__name__, None) is pattern):
                    matches = isinstance(self._value, pattern)
                else:
                    # It's a predicate function
                    matches = bool(pattern(self._value))
            else:
                # Pattern is a literal value
                matches = self._value == pattern

            # Apply guard condition if present
            if matches and guard:
                matches = bool(guard(self._value))

            return matches

        except Exception:
            # If pattern matching fails, consider it a non-match
            return False

def match(value: T) -> PatternMatcher:
    """
    Start pattern matching on a value.
    
    Args:
        value: Value to match against patterns
        
    Returns:
        PatternMatcher instance for fluent API
        
    Example:
        >>> result = match(42).case(int, lambda x: "integer").execute()
    """
    return PatternMatcher(value)

# Utility functions for common patterns
def is_even(x: Union[int, float]) -> bool:
    """Check if number is even."""
    return isinstance(x, (int, float)) and x % 2 == 0

def is_odd(x: Union[int, float]) -> bool:
    """Check if number is odd."""
    return isinstance(x, (int, float)) and x % 2 != 0

def is_positive(x: Union[int, float]) -> bool:
    """Check if number is positive."""
    return isinstance(x, (int, float)) and x > 0

def is_negative(x: Union[int, float]) -> bool:
    """Check if number is negative."""
    return isinstance(x, (int, float)) and x < 0

def is_zero(x: Union[int, float]) -> bool:
    """Check if number is zero."""
    return isinstance(x, (int, float)) and x == 0

def is_empty(x: Union[str, List, Dict, Tuple, set]) -> bool:
    """Check if container is empty."""
    return hasattr(x, '__len__') and len(x) == 0

def is_none(x: Any) -> bool:
    """Check if value is None."""
    return x is None

def is_truthy(x: Any) -> bool:
    """Check if value is truthy."""
    return bool(x)

def is_falsy(x: Any) -> bool:
    """Check if value is falsy."""
    return not bool(x)

# Pattern matching for multiple values
def match_all(*values: T) -> 'MultiValueMatcher':
    """
    Pattern match against multiple values simultaneously.
    
    Args:
        values: Values to match against
        
    Returns:
        MultiValueMatcher for matching multiple values
        
    Example:
        >>> result = match_all(1, "hello").case((int, str), lambda x, y: f"{x}: {y}").execute()
    """
    return MultiValueMatcher(values)

class MultiValueMatcher:
    """Pattern matcher for multiple values."""
    
    def __init__(self, values: Tuple[T, ...]):
        self._values = values
        self._cases: List[Tuple[Tuple[Pattern, ...], Callable]] = []
        self._matched = False
        self._result = None
    
    def case(self, patterns: Tuple[Pattern, ...], handler: Callable[..., R]) -> 'MultiValueMatcher':
        """
        Add a case for multiple patterns.
        
        Args:
            patterns: Tuple of patterns, one for each value
            handler: Function to call with all values if all patterns match
            
        Returns:
            Self for method chaining
        """
        if self._matched or len(patterns) != len(self._values):
            return self
        
        self._cases.append((patterns, handler))
        
        # Check if all patterns match
        if all(self._matches_single_pattern(val, pat) for val, pat in zip(self._values, patterns)):
            self._matched = True
            self._result = handler(*self._values)
        
        return self
    
    def default(self, handler: Callable[..., R]) -> R:
        """Add default case for multiple values."""
        if self._matched:
            return self._result
        return handler(*self._values)
    
    def execute(self, exhaustive: bool = False) -> R:
        """Execute multi-value pattern matching."""
        if self._matched:
            return self._result
        
        if exhaustive:
            raise MatchError(f"No pattern matched values: {self._values}")
        
        return None
    
    def _matches_single_pattern(self, value: Any, pattern: Pattern) -> bool:
        """Check if a single value matches a pattern."""
        # Reuse the matching logic from PatternMatcher
        temp_matcher = PatternMatcher(value)
        return temp_matcher._matches_pattern(pattern)

# Convenience functions for creating common patterns
class Patterns:
    """Namespace for common patterns."""
    
    @staticmethod
    def any_of(*values: Any) -> Predicate:
        """Create pattern that matches any of the given values."""
        return lambda x: x in values
    
    @staticmethod
    def none_of(*values: Any) -> Predicate:
        """Create pattern that matches none of the given values.""" 
        return lambda x: x not in values
    
    @staticmethod
    def instance_of(*types: Type) -> Predicate:
        """Create pattern that matches any of the given types."""
        return lambda x: isinstance(x, types)
    
    @staticmethod
    def length(n: int) -> Predicate:
        """Create pattern that matches containers of specific length."""
        return lambda x: hasattr(x, '__len__') and len(x) == n
    
    @staticmethod
    def length_between(min_len: int, max_len: int) -> Predicate:
        """Create pattern that matches containers within length range."""
        return lambda x: hasattr(x, '__len__') and min_len <= len(x) <= max_len
    
    @staticmethod
    def starts_with(prefix: str) -> Predicate:
        """Create pattern that matches strings starting with prefix."""
        return lambda x: isinstance(x, str) and x.startswith(prefix)
    
    @staticmethod
    def ends_with(suffix: str) -> Predicate:
        """Create pattern that matches strings ending with suffix."""
        return lambda x: isinstance(x, str) and x.endswith(suffix)
    
    @staticmethod
    def contains(substring: str) -> Predicate:
        """Create pattern that matches strings containing substring."""
        return lambda x: isinstance(x, str) and substring in x

__all__ = [
    'match', 'match_all', 'PatternMatcher', 'MultiValueMatcher',
    'MatchError', 'ExhaustivenessError',
    'is_even', 'is_odd', 'is_positive', 'is_negative', 'is_zero',
    'is_empty', 'is_none', 'is_truthy', 'is_falsy',
    'Patterns'
]