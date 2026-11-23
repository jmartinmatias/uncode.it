"""select -- Pattern matching primitive.

Maps an input to one of N branches based on matching conditions.
Evaluates cases in order and short-circuits on first match.

Exports:
    select(cases, default_case=None)
    select_async(cases, default_case=None)
    SelectCase
    select_value(value_map, default_case=None)   (convenience)
    select_type(type_map, default_case=None)      (convenience)
"""

from __future__ import annotations

import inspect
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Optional, TypeVar, Union

__all__ = ["SelectCase", "select", "select_async", "select_value", "select_type"]

T = TypeVar("T")
U = TypeVar("U")


# -- data types --------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class SelectCase:
    """A single case: ``when`` predicate and ``then`` handler.

    Attributes:
        when: Predicate that tests if this case matches.
        then: Handler invoked with the input when matched.
    """

    when: Callable[[Any], bool]
    then: Callable[[Any], Any]


# -- helpers -----------------------------------------------------------------

def _normalize(
    cases: list[Union[SelectCase, dict[str, Callable[..., Any]]]],
) -> list[SelectCase]:
    """Accept both ``SelectCase`` and dict forms."""
    return [
        SelectCase(c["when"], c["then"]) if isinstance(c, dict) else c
        for c in cases
    ]


# -- select ------------------------------------------------------------------

def select(
    cases: list[Union[SelectCase, dict[str, Callable[..., Any]]]],
    default_case: Optional[Callable[[T], U]] = None,
) -> Callable[[T], Optional[U]]:
    """Create a pattern-matching function.

    Evaluates cases in order, short-circuiting on the first match.
    Pure and composable -- returns a function, not a result.

    Args:
        cases: Ordered list of ``SelectCase`` or dicts with
               ``when`` and ``then`` keys.
        default_case: Fallback handler when no case matches.

    Returns:
        A pure function that dispatches to the first matching case.
        Returns ``None`` when no case matches and no default is given.
    """
    normalized = _normalize(cases)

    def _selector(input_value: T) -> Optional[U]:
        for case in normalized:
            if case.when(input_value):
                return case.then(input_value)
        if default_case is not None:
            return default_case(input_value)
        return None

    return _selector


# -- select_async ------------------------------------------------------------

def select_async(
    cases: list[Union[SelectCase, dict[str, Callable[..., Any]]]],
    default_case: Optional[Union[Callable[[T], U], Callable[[T], Awaitable[U]]]] = None,
) -> Callable[[T], Awaitable[Optional[U]]]:
    """Async variant of ``select`` supporting async ``when``/``then``.

    Args:
        cases: Ordered list of cases (``when``/``then`` may be async).
        default_case: Optional sync or async fallback handler.

    Returns:
        An async pattern-matching function.
    """
    normalized = _normalize(cases)

    async def _call(fn: Callable[..., Any], value: Any) -> Any:
        # Await whatever comes back if it can be awaited. Asking "is fn a coroutine function?" misses
        # a plain function that returns a coroutine (lambda x: check(x)): the un-run coroutine counts
        # as true, so the first case always matched.
        result = fn(value)
        if inspect.isawaitable(result):
            result = await result
        return result

    async def _selector(input_value: T) -> Optional[U]:
        for case in normalized:
            if await _call(case.when, input_value):
                return await _call(case.then, input_value)
        if default_case is not None:
            return await _call(default_case, input_value)
        return None

    return _selector


# -- convenience factories ---------------------------------------------------

def select_value(
    value_map: dict[Any, Callable[[T], U]],
    default_case: Optional[Callable[[T], U]] = None,
) -> Callable[[T], Optional[U]]:
    """Pattern match by direct value equality.

    Args:
        value_map: ``{value: handler}`` mapping.
        default_case: Optional fallback.

    Returns:
        A selector function.
    """
    cases = [
        SelectCase(lambda x, v=val: x == v, handler)
        for val, handler in value_map.items()
    ]
    return select(cases, default_case)


def select_type(
    type_map: dict[type, Callable[[T], U]],
    default_case: Optional[Callable[[T], U]] = None,
) -> Callable[[T], Optional[U]]:
    """Pattern match by ``isinstance`` check.

    Args:
        type_map: ``{type: handler}`` mapping.
        default_case: Optional fallback.

    Returns:
        A selector function.
    """
    cases = [
        SelectCase(lambda x, t=tp: isinstance(x, t), handler)
        for tp, handler in type_map.items()
    ]
    return select(cases, default_case)
