"""
matcher — Pattern Matching & Case Expressions

Provides readable case expressions for matching on values, types, and
predicates without complex if/else chains.

Pattern resolution order:
    1. **Type patterns** — ``isinstance(value, pattern)`` when pattern is a type.
    2. **Compiled regex** — ``pattern.match(str(value))`` for ``re.Pattern``.
    3. **Callable predicates** — ``bool(pattern(value))``. A built-in function
       such as ``callable`` or ``any`` is a predicate like any other.
    4. **Literal values** — equal to the pattern, for everything else.

    Two rules from level 0 hold in 1 and 4: ``True`` and ``False`` are booleans,
    not numbers, and NaN fits NaN.

    A test or a guard that raises lets its error out; it is not a non-match.
"""

from __future__ import annotations

import builtins
import re
from dataclasses import dataclass
from typing import (
    Any, Callable, Dict, List, Optional, Tuple, Type, Union,
)

T = TypeVar = Any  # simplified for broad compatibility

# Type aliases
Handler = Callable[..., Any]
Predicate = Callable[[Any], bool]
Pattern = Any


class MatchError(Exception):
    """Raised when no patterns match and no default is provided."""


class ExhaustivenessError(Exception):
    """Raised when pattern matching is not exhaustive."""


@dataclass(frozen=True, slots=True)
class MatchCase:
    """A single case in pattern matching."""
    pattern: Any
    handler: Any
    guard: Optional[Callable] = None


# ── Pattern matching logic ───────────────────────────────────────────────

def _is_builtin_type(obj: Any) -> bool:
    """Return ``True`` if *obj* is a type like ``int`` or ``str``.

    A built-in *function* such as ``callable``, ``any`` or ``len`` is not a type:
    it is a predicate like any other. (It used to be taken for a type, and then
    never matched anything.)
    """
    return isinstance(obj, type)


def _fits_type(value: Any, pattern: type) -> bool:
    """``isinstance``, except that ``True`` and ``False`` are booleans and not numbers,
    as at level 0 where every value has exactly one kind."""
    if isinstance(value, bool) and pattern is not bool and pattern is not object:
        return False
    return isinstance(value, pattern)


def _same_value(value: Any, pattern: Any) -> bool:
    """Equality for a literal pattern, following the level 0 rule for equals: a boolean
    never equals a number, and NaN fits NaN, so that a value always fits itself."""
    if isinstance(value, bool) != isinstance(pattern, bool):
        return False
    return value == pattern or (value != value and pattern != pattern)


_RE_TYPE = type(re.compile(''))


def _matches_pattern(value: Any, pattern: Any, guard: Optional[Callable] = None) -> bool:
    """Check if *value* matches *pattern* (and optional *guard*).

    A test or a guard that fails with an error lets the error out. (Until
    24 Nov 2026 it counted as "does not fit" and the matcher moved on, which
    hid bugs in tests.) Comparing with a literal never raises: values that
    cannot be compared do not fit.
    """
    if isinstance(pattern, type):
        matched = _fits_type(value, pattern)
    elif isinstance(pattern, _RE_TYPE):
        matched = bool(pattern.match(str(value))) if isinstance(value, str) else False
    elif callable(pattern):
        matched = bool(pattern(value))
    else:
        try:
            matched = _same_value(value, pattern)
        except Exception:
            matched = False  # two values that cannot be compared are not the same value

    if matched and guard is not None:
        matched = bool(guard(value))
    return matched


# ── PatternMatcher (single value) ────────────────────────────────────────

def _fits_part(part: Any, value: Any) -> bool:
    """Whether *value* fits one part of a shape."""
    if isinstance(part, dict):
        # A record shape: every named key must fit. Keys it does not name are not looked at.
        if not isinstance(value, dict):
            return False
        return all(key in value and _fits_part(sub, value[key]) for key, sub in part.items())
    if isinstance(part, (list, tuple)):
        # A list shape: a list or tuple of the same length whose items fit one by one.
        if not isinstance(value, (list, tuple)) or len(value) != len(part):
            return False
        return all(_fits_part(sub, item) for sub, item in zip(part, value))
    return _matches_pattern(value, part)


def shape(parts: Any) -> Callable[[Any], bool]:
    """A pattern that takes a value apart: it fits when every named part fits.

    A dict ``{'kind': 'circle', 'r': float}`` fits any dict whose ``kind`` and ``r`` fit;
    other keys are ignored, and a missing key does not fit. A list or tuple ``[str, int]``
    fits a list or tuple of exactly two items that fit. A part can be anything ``case``
    takes (a type, a test, a regular expression, a plain value) or another shape. The
    handler gets the whole value; a shape checks the parts, it does not hand them out.

    Example::

        (match(event)
            .case(shape({'kind': 'click', 'at': [int, int]}), on_click)
            .default(ignore))
    """
    return lambda value: _fits_part(parts, value)


class PatternMatcher:
    """Fluent pattern matcher for a single value.

    Example::

        result = (match(42)
            .case(int, lambda x: f"int: {x}")
            .default(lambda x: "other"))
    """

    __slots__ = ('_value', '_cases', '_matched', '_result')

    def __init__(self, value: Any) -> None:
        self._value = value
        self._cases: List[MatchCase] = []
        self._matched = False
        self._result: Any = None

    def case(
        self,
        pattern: Any,
        handler: Callable,
        guard: Optional[Callable] = None,
    ) -> PatternMatcher:
        """Add a case. First match wins; subsequent cases are skipped."""
        if self._matched:
            return self
        self._cases.append(MatchCase(pattern, handler, guard))
        if _matches_pattern(self._value, pattern, guard):
            self._matched = True
            self._result = handler(self._value)
        return self

    def case_when(self, predicate: Callable, handler: Callable) -> PatternMatcher:
        """Shorthand for ``case(predicate, handler)``."""
        return self.case(predicate, handler)

    def case_type(self, type_class: type, handler: Callable) -> PatternMatcher:
        """Shorthand for ``case(type_class, handler)``."""
        return self.case(type_class, handler)

    def case_value(self, value: Any, handler: Callable) -> PatternMatcher:
        """Shorthand for ``case(value, handler)`` (exact equality)."""
        return self.case(value, handler)

    def case_regex(self, pattern: str, handler: Callable) -> PatternMatcher:
        """Match a regex pattern against string values."""
        if self._matched or not isinstance(self._value, str):
            return self
        compiled = re.compile(pattern)
        m = compiled.match(self._value)
        if m is not None:
            self._matched = True
            groups = m.groups() if m.groups() else (m.group(0),)
            self._result = handler(groups)
        return self

    def case_in(self, container: Any, handler: Callable) -> PatternMatcher:
        """Match if ``value in container``."""
        return self.case(lambda x: x in container, handler)

    def case_range(
        self,
        start: Union[int, float],
        end: Union[int, float],
        handler: Callable,
        inclusive: bool = True,
    ) -> PatternMatcher:
        """Match if value is in a numeric range."""
        if inclusive:
            pred = lambda x: isinstance(x, (int, float)) and start <= x <= end
        else:
            pred = lambda x: isinstance(x, (int, float)) and start < x < end
        return self.case(pred, handler)

    def default(self, handler: Callable) -> Any:
        """Provide a default handler and execute the match."""
        if self._matched:
            return self._result
        return handler(self._value)

    def execute(self, exhaustive: bool = False) -> Any:
        """Execute the match without a default.

        Raises:
            MatchError: If *exhaustive* is ``True`` and nothing matched.
        """
        if self._matched:
            return self._result
        if exhaustive:
            raise MatchError(f"No pattern matched value: {self._value}")
        return None

    # Keep for internal use by MultiValueMatcher
    def _matches_pattern(self, pattern: Any, guard: Optional[Callable] = None) -> bool:
        return _matches_pattern(self._value, pattern, guard)


# ── MultiValueMatcher ────────────────────────────────────────────────────

class MultiValueMatcher:
    """Pattern matcher for multiple values simultaneously."""

    __slots__ = ('_values', '_cases', '_matched', '_result')

    def __init__(self, values: Tuple) -> None:
        self._values = values
        self._cases: list = []
        self._matched = False
        self._result: Any = None

    def case(self, patterns: Tuple, handler: Callable) -> MultiValueMatcher:
        """Add a case for multiple patterns (one per value)."""
        if self._matched or len(patterns) != len(self._values):
            return self
        self._cases.append((patterns, handler))
        if all(
            _matches_pattern(val, pat)
            for val, pat in zip(self._values, patterns)
        ):
            self._matched = True
            self._result = handler(*self._values)
        return self

    def default(self, handler: Callable) -> Any:
        """Provide a default handler and execute."""
        if self._matched:
            return self._result
        return handler(*self._values)

    def execute(self, exhaustive: bool = False) -> Any:
        """Execute without a default."""
        if self._matched:
            return self._result
        if exhaustive:
            raise MatchError(f"No pattern matched values: {self._values}")
        return None


# ── Factory functions ────────────────────────────────────────────────────

def match(value: Any) -> PatternMatcher:
    """Start pattern matching on *value*.

    Example:
        >>> match(42).case(int, lambda x: "integer").execute()
        'integer'
    """
    return PatternMatcher(value)


def match_all(*values: Any) -> MultiValueMatcher:
    """Pattern match against multiple values simultaneously."""
    return MultiValueMatcher(values)


# ── Common predicates ────────────────────────────────────────────────────

def is_even(x: Any) -> bool:
    """True if *x* is an even number."""
    return isinstance(x, (int, float)) and x % 2 == 0


def is_odd(x: Any) -> bool:
    """True if *x* is an odd number."""
    return isinstance(x, (int, float)) and x % 2 != 0


def is_positive(x: Any) -> bool:
    """True if *x* > 0."""
    return isinstance(x, (int, float)) and x > 0


def is_negative(x: Any) -> bool:
    """True if *x* < 0."""
    return isinstance(x, (int, float)) and x < 0


def is_zero(x: Any) -> bool:
    """True if *x* == 0."""
    return isinstance(x, (int, float)) and x == 0


def is_empty(x: Any) -> bool:
    """True if *x* is an empty container."""
    return hasattr(x, '__len__') and len(x) == 0


def is_none(x: Any) -> bool:
    """True if *x* is ``None``."""
    return x is None


def is_truthy(x: Any) -> bool:
    """True if ``bool(x)`` is ``True``."""
    return bool(x)


def is_falsy(x: Any) -> bool:
    """True if ``bool(x)`` is ``False``."""
    return not bool(x)


# ── Patterns namespace ───────────────────────────────────────────────────

class Patterns:
    """Namespace for reusable pattern constructors."""

    @staticmethod
    def any_of(*values: Any) -> Callable:
        """Match any of the given values."""
        s = frozenset(values)
        return lambda x: x in s

    @staticmethod
    def none_of(*values: Any) -> Callable:
        """Match none of the given values."""
        s = frozenset(values)
        return lambda x: x not in s

    @staticmethod
    def instance_of(*types: type) -> Callable:
        """Match any of the given types."""
        return lambda x: isinstance(x, types)

    @staticmethod
    def length(n: int) -> Callable:
        """Match containers of length *n*."""
        return lambda x: hasattr(x, '__len__') and len(x) == n

    @staticmethod
    def length_between(min_len: int, max_len: int) -> Callable:
        """Match containers with ``min_len <= len(x) <= max_len``."""
        return lambda x: hasattr(x, '__len__') and min_len <= len(x) <= max_len

    @staticmethod
    def starts_with(prefix: str) -> Callable:
        """Match strings starting with *prefix*."""
        return lambda x: isinstance(x, str) and x.startswith(prefix)

    @staticmethod
    def ends_with(suffix: str) -> Callable:
        """Match strings ending with *suffix*."""
        return lambda x: isinstance(x, str) and x.endswith(suffix)

    @staticmethod
    def contains(substring: str) -> Callable:
        """Match strings containing *substring*."""
        return lambda x: isinstance(x, str) and substring in x


__all__ = [
    'match', 'match_all', 'shape', 'PatternMatcher', 'MultiValueMatcher',
    'MatchError', 'ExhaustivenessError',
    'is_even', 'is_odd', 'is_positive', 'is_negative', 'is_zero',
    'is_empty', 'is_none', 'is_truthy', 'is_falsy',
    'Patterns',
]
