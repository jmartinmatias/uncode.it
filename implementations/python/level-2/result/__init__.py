"""
result — Error Handling Without Exceptions

Represent computation outcomes (success or failure) as first-class values,
eliminating try/catch and enabling composable error handling.

A result is either Ok(value) or Err(error).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable, Generic, TypeVar, Optional, List, Iterable

T = TypeVar("T")
U = TypeVar("U")
E = TypeVar("E")
F = TypeVar("F")
R = TypeVar("R")


@dataclass(frozen=True)
class Ok(Generic[T]):
    """Represents a successful computation result."""
    value: T

    def __repr__(self) -> str:
        return f"Ok({self.value!r})"

    def __bool__(self) -> bool:
        """A success is a yes, whatever it holds: Ok(0) and Ok(None) too."""
        return True


@dataclass(frozen=True)
class Err(Generic[E]):
    """Represents a failed computation result."""
    error: E

    def __repr__(self) -> str:
        return f"Err({self.error!r})"

    def __bool__(self) -> bool:
        """A failure is a no, so that `if machine.send(event):` asks what it seems to ask.
        Until 25 Nov 2026 an Err was truthy like any object, and a refusal read as a success."""
        return False


# One pair of classes, however often this file is loaded. Bricks load the bricks they build on
# by file, each under a name of its own, so without this a worker's Ok and a state machine's Ok
# were different classes, and is_ok refused a result that came from another brick.
import sys as _sys
import types as _types

_shared = _sys.modules.get("uncode_result_classes")
if _shared is None:
    _shared = _types.ModuleType("uncode_result_classes")
    _shared.Ok, _shared.Err = Ok, Err
    _sys.modules["uncode_result_classes"] = _shared
else:
    Ok, Err = _shared.Ok, _shared.Err

# The Result type alias
from typing import Union
Result = Union[Ok[T], Err[E]]


def _require(result: Any) -> Any:
    """A value that is neither Ok nor Err is a mistake in the caller, not a failed result.

    Until 24 Nov 2026 such a value was quietly treated as an error (unwrap_or gave the
    default, unwrap gave None) or handed back as if it were a result.
    """
    if not isinstance(result, (Ok, Err)):
        raise TypeError(f"expected a result (Ok or Err), got {type(result).__name__}")
    return result


def _same(a: Any, b: Any) -> bool:
    """Equal, where a thing always equals itself (NaN included)."""
    return a is b or a == b


def ok(value: T) -> Ok[T]:
    """
    Wrap a success value.

    Args:
        value: The success value

    Returns:
        Ok wrapping the value

    Example:
        >>> ok(42)
        Ok(42)
    """
    return Ok(value)


def err(error: E) -> Err[E]:
    """
    Wrap an error value.

    Args:
        error: The error value (string, exception, custom type)

    Returns:
        Err wrapping the error

    Example:
        >>> err("user not found")
        Err('user not found')
    """
    return Err(error)


def is_ok(result: Result) -> bool:
    """
    Check if result is success.

    Args:
        result: A result value

    Returns:
        True if Ok, False if Err

    Example:
        >>> is_ok(ok(42))
        True
        >>> is_ok(err("failed"))
        False
    """
    return isinstance(_require(result), Ok)


def is_err(result: Result) -> bool:
    """
    Check if result is error.

    Args:
        result: A result value

    Returns:
        True if Err, False if Ok

    Example:
        >>> is_err(err("failed"))
        True
        >>> is_err(ok(42))
        False
    """
    return isinstance(_require(result), Err)


def unwrap(result: Result[T, E]) -> T:
    """
    Extract success value or raise if Err.

    Args:
        result: A result value

    Returns:
        The success value if Ok

    Raises:
        ValueError: If the result is Err, with the error as message

    Example:
        >>> unwrap(ok(42))
        42
        >>> unwrap(err("failed"))  # raises ValueError
    """
    if isinstance(result, Ok):
        return result.value
    error = _require(result).error
    if isinstance(error, BaseException):
        # The original error, unchanged: its type and traceback are what the caller needs.
        raise error
    failure = ValueError(str(error))
    failure.error = error  # type: ignore[attr-defined]
    raise failure


def unwrap_or(result: Result[T, E], default: T) -> T:
    """
    Extract success or return default.

    Args:
        result: A result value
        default: Value to return if Err

    Returns:
        The success value if Ok, else default

    Example:
        >>> unwrap_or(ok(42), 0)
        42
        >>> unwrap_or(err("failed"), 0)
        0
    """
    if isinstance(result, Ok):
        return result.value
    _require(result)
    return default


def unwrap_err(result: Result[T, E]) -> E:
    """
    Extract error value, raise if Ok.

    Args:
        result: A result value

    Returns:
        The error value if Err

    Raises:
        ValueError: If the result is Ok

    Example:
        >>> unwrap_err(err("failed"))
        'failed'
        >>> unwrap_err(ok(42))  # raises ValueError
    """
    if isinstance(result, Err):
        return result.error
    _require(result)
    raise ValueError("Called unwrapErr on Ok")


def map(result: Result[T, E], fn: Callable[[T], U]) -> Result[U, E]:
    """
    Apply function to success value, pass through error.

    Args:
        result: A result value
        fn: Function to apply to the success value

    Returns:
        Ok(fn(value)) if Ok, else Err unchanged

    Example:
        >>> map(ok(5), lambda x: x * 2)
        Ok(10)
        >>> map(err("failed"), lambda x: x * 2)
        Err('failed')
    """
    if isinstance(result, Ok):
        return Ok(fn(result.value))
    return _require(result)


def map_err(result: Result[T, E], fn: Callable[[E], F]) -> Result[T, F]:
    """
    Apply function to error value, pass through success.

    Args:
        result: A result value
        fn: Function to apply to the error value

    Returns:
        Ok unchanged if Ok, else Err(fn(error))

    Example:
        >>> map_err(err("failed"), lambda e: f"Error: {e}")
        Err('Error: failed')
        >>> map_err(ok(5), lambda e: f"Error: {e}")
        Ok(5)
    """
    if isinstance(result, Ok):
        return result
    return Err(fn(_require(result).error))


def flat_map(result: Result[T, E], fn: Callable[[T], Result[U, E]]) -> Result[U, E]:
    """
    Apply function that returns result, flatten result.

    Args:
        result: A result value
        fn: Function that takes a value and returns a result

    Returns:
        fn(value) if Ok, else Err unchanged

    Example:
        >>> flat_map(ok(5), lambda x: ok(x * 2))
        Ok(10)
        >>> flat_map(ok(5), lambda x: err("too big"))
        Err('too big')
        >>> flat_map(err("failed"), lambda x: ok(x))
        Err('failed')
    """
    if isinstance(result, Ok):
        return fn(result.value)
    return _require(result)


# Aliases per spec
and_then = flat_map


def flat_map_err(result: Result[T, E], fn: Callable[[E], Result[T, F]]) -> Result[T, F]:
    """
    Apply function to error that returns result, flatten.

    Args:
        result: A result value
        fn: Function that takes an error and returns a result

    Returns:
        Ok unchanged if Ok, else fn(error)

    Example:
        >>> flat_map_err(err("not found"), lambda e: ok("default"))
        Ok('default')
        >>> flat_map_err(ok(5), lambda e: ok(0))
        Ok(5)
    """
    if isinstance(result, Ok):
        return result
    return fn(_require(result).error)


def or_else(result: Result[T, E], fn: Callable[[E], Result[T, F]]) -> Result[T, F]:
    """
    If Err, apply function returning result, else pass through Ok.
    Alias for flat_map_err.

    Args:
        result: A result value
        fn: Recovery function that takes error and returns result

    Returns:
        Ok unchanged if Ok, else fn(error)

    Example:
        >>> or_else(err("not found"), lambda e: ok("default"))
        Ok('default')
    """
    return flat_map_err(result, fn)


def fold(result: Result[T, E], when_err: Callable[[E], R], when_ok: Callable[[T], R]) -> R:
    """
    Case expression: extract value using handler for each case.

    Args:
        result: A result value
        when_err: Callable invoked with error when Err
        when_ok: Callable invoked with value when Ok

    Returns:
        Result of the appropriate handler

    Example:
        >>> fold(ok(5), lambda e: "error", lambda x: f"success: {x}")
        'success: 5'
        >>> fold(err("failed"), lambda e: f"error: {e}", lambda x: "ok")
        'error: failed'
    """
    if isinstance(result, Ok):
        return when_ok(result.value)
    return when_err(_require(result).error)


def try_catch(fn: Callable[[], T]) -> Result[T, Exception]:
    """
    Wrap imperative function that throws, return result.

    Args:
        fn: A callable that may raise an exception

    Returns:
        Ok(return_value) if fn succeeds, Err(exception) if it raises

    Example:
        >>> import json
        >>> try_catch(lambda: json.loads('{"a": 1}'))
        Ok({'a': 1})
        >>> try_catch(lambda: json.loads('invalid'))  # Err(JSONDecodeError)
    """
    try:
        return Ok(fn())
    except Exception as e:
        return Err(e)


def all_ok(results: Iterable[Result[T, E]]) -> Result[List[T], E]:
    """
    Combine multiple results; succeed if all Ok, fail on first Err.

    Args:
        results: Iterable of result values

    Returns:
        Ok([values]) if all Ok, else Err(first_error)

    Example:
        >>> all_ok([ok(1), ok(2), ok(3)])
        Ok([1, 2, 3])
        >>> all_ok([ok(1), err("b"), ok(3)])
        Err('b')
        >>> all_ok([])
        Ok([])
    """
    values = []
    for r in results:
        if isinstance(r, Ok):
            values.append(r.value)
        else:
            return _require(r)
    return Ok(values)


def equals(
    res1: Result[T, E],
    res2: Result[T, E],
    eq_fn: Optional[Callable[[T, T], bool]] = None,
    eq_err_fn: Optional[Callable[[E, E], bool]] = None,
) -> bool:
    """
    Compare two results for equality.

    Args:
        res1: First result
        res2: Second result
        eq_fn: Optional custom equality function for values. Defaults to ==
        eq_err_fn: Optional custom equality function for errors. Defaults to ==

    A result always equals itself, also when it holds a value that is not equal to
    itself (NaN).

    Returns:
        True if both are Ok with equal values or both Err with equal errors

    Example:
        >>> equals(ok(5), ok(5))
        True
        >>> equals(err("a"), err("a"))
        True
        >>> equals(ok(5), err("a"))
        False
    """
    _require(res1)
    _require(res2)
    compare = eq_fn or _same
    compare_err = eq_err_fn or _same

    if isinstance(res1, Ok) and isinstance(res2, Ok):
        return bool(compare(res1.value, res2.value))
    elif isinstance(res1, Err) and isinstance(res2, Err):
        return bool(compare_err(res1.error, res2.error))
    return False


__all__ = [
    "Ok",
    "Err",
    "Result",
    "ok",
    "err",
    "is_ok",
    "is_err",
    "unwrap",
    "unwrap_or",
    "unwrap_err",
    "map",
    "map_err",
    "flat_map",
    "and_then",
    "flat_map_err",
    "or_else",
    "fold",
    "try_catch",
    "all_ok",
    "equals",
]
