"""filter -- Keep elements that satisfy a predicate.

Curried: ``filter(predicate)`` returns a function waiting for a collection.
The predicate receives ``(element, index)``; the index argument is optional.

Exports:
    filter(predicate)
    filter_async(predicate)
"""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Awaitable, Callable, Iterable, TypeVar, Union

__all__ = [
    "filter",
    "filter_async",
    "filter_truthy",
    "filter_not_none",
    "filter_type",
    "filter_unique",
    "filter_by_attribute",
    "filter_range",
    "compose_filters",
]

T = TypeVar("T")


# -- helpers -----------------------------------------------------------------

def _accepts_index(fn: Callable[..., Any], without_index: int = 1) -> bool:
    """True when *fn* cannot be called without the index: it has more required positional
    parameters than the call without it supplies.

    The index is never guessed into an optional parameter. Before 23 Nov 2026 any second
    positional parameter received it, so ``map(round)([1.26, 2.57])`` gave ``[1.0, 2.6]``
    (the position became the number of digits), and a ``*args`` function got it too.
    """
    try:
        sig = inspect.signature(fn)
    except (ValueError, TypeError):
        return False
    required = [
        p
        for p in sig.parameters.values()
        if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
        and p.default is inspect.Parameter.empty
    ]
    return len(required) > without_index

async def _settle(value: Any) -> Any:
    """Await whatever came back if it can be awaited. Asking "is fn a coroutine function?" misses a
    plain function that returns a coroutine (lambda x: fetch(x)), whose coroutine was then used
    un-run, as if it were the answer."""
    if inspect.isawaitable(value):
        return await value
    return value


# -- filter ------------------------------------------------------------------

def filter(
    predicate: Callable[..., bool],
) -> Callable[[Iterable[T]], list[T]]:
    """Create a curried filter that keeps elements matching *predicate*.

    The predicate may accept ``(element)`` or ``(element, index)``.  Truthy
    (not strict ``True``) values pass.

    Args:
        predicate: Test function for each element.

    Returns:
        A function that filters any iterable and returns a list.
    """
    uses_index = _accepts_index(predicate)

    if uses_index:
        def _filterer(collection: Iterable[T]) -> list[T]:
            return [
                item
                for idx, item in enumerate(collection)
                if predicate(item, idx)
            ]
    else:
        def _filterer(collection: Iterable[T]) -> list[T]:
            return [item for item in collection if predicate(item)]

    return _filterer


# -- filter_async ------------------------------------------------------------

def filter_async(
    predicate: Union[
        Callable[..., bool],
        Callable[..., Awaitable[bool]],
    ],
) -> Callable[[Iterable[T]], Awaitable[list[T]]]:
    """Async variant of ``filter`` for async predicates.

    Args:
        predicate: Sync or async test function.

    Returns:
        An async function that filters an iterable.
    """
    uses_index = _accepts_index(predicate)
    is_async = asyncio.iscoroutinefunction(predicate)

    async def _filterer(collection: Iterable[T]) -> list[T]:
        result: list[T] = []
        for idx, item in enumerate(collection):
            match = await _settle(predicate(item, idx) if uses_index else predicate(item))
            if match:
                result.append(item)
        return result

    return _filterer


# -- convenience factories ---------------------------------------------------

def filter_truthy() -> Callable[[Iterable[T]], list[T]]:
    """Filter to keep only truthy values."""
    return filter(lambda x: bool(x))


def filter_not_none() -> Callable[[Iterable[T]], list[T]]:
    """Filter to keep only non-None values."""
    return filter(lambda x: x is not None)


def filter_type(target_type: type) -> Callable[[Iterable[Any]], list[Any]]:
    """Filter to keep only elements of *target_type*."""
    return filter(lambda x: isinstance(x, target_type))


def filter_unique() -> Callable[[Iterable[T]], list[T]]:
    """Filter to keep only unique elements (first occurrence)."""

    def _unique(collection: Iterable[T]) -> list[T]:
        seen: set[Any] = set()
        result: list[T] = []
        for item in collection:
            if item not in seen:
                seen.add(item)
                result.append(item)
        return result

    return _unique


def filter_by_attribute(attr_name: str, value: Any) -> Callable[[Iterable[Any]], list[Any]]:
    """Filter to keep elements where *attr_name* equals *value*."""

    def _filterer(collection: Iterable[Any]) -> list[Any]:
        result: list[Any] = []
        for item in collection:
            try:
                attr_val = item.get(attr_name) if isinstance(item, dict) else getattr(item, attr_name, None)
                if attr_val == value:
                    result.append(item)
            except (AttributeError, KeyError):
                continue
        return result

    return _filterer


def filter_range(
    min_val: Any = None,
    max_val: Any = None,
) -> Callable[[Iterable[Any]], list[Any]]:
    """Filter to keep elements within [min_val, max_val]."""

    def _filterer(collection: Iterable[Any]) -> list[Any]:
        result: list[Any] = []
        for item in collection:
            try:
                if min_val is not None and item < min_val:
                    continue
                if max_val is not None and item > max_val:
                    continue
                result.append(item)
            except TypeError:
                continue
        return result

    return _filterer


def compose_filters(
    *filters: Callable[[Iterable[T]], list[T]],
) -> Callable[[Iterable[T]], list[T]]:
    """Compose multiple filter functions into one (applied in order)."""

    def _composed(collection: Iterable[T]) -> list[T]:
        result: Any = collection
        for f in filters:
            result = f(result)
        return result

    return _composed
