"""map -- Apply a transformation to every element in a collection.

Curried: ``map(fn)`` returns a function waiting for a collection.
The transformer receives ``(element, index)``; the index argument is optional.

Exports:
    map(fn)
    map_async(fn)
    map_items(fn)         (convenience -- no index)
    map_with_index()      (convenience -- returns (index, element) tuples)
"""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Awaitable, Callable, Iterable, TypeVar, Union

__all__ = [
    "map",
    "map_async",
    "map_items",
    "map_with_index",
    "map_to_string",
    "map_to_int",
    "map_to_float",
    "map_attribute",
    "map_method",
    "map_enumerate",
    "map_safe",
    "map_nested",
    "chain_maps",
]

T = TypeVar("T")
U = TypeVar("U")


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


# -- map ---------------------------------------------------------------------

def map(fn: Callable[..., U]) -> Callable[[Iterable[T]], list[U]]:
    """Create a curried map that transforms every element using *fn*.

    The transformer may accept ``(element)`` or ``(element, index)``.

    Args:
        fn: Transformation function.

    Returns:
        A function that transforms any iterable into a list.
    """
    uses_index = _accepts_index(fn)

    if uses_index:
        def _mapper(collection: Iterable[T]) -> list[U]:
            return [fn(item, idx) for idx, item in enumerate(collection)]
    else:
        def _mapper(collection: Iterable[T]) -> list[U]:
            return [fn(item) for item in collection]

    return _mapper


# -- map_async ---------------------------------------------------------------

def map_async(
    fn: Union[Callable[..., U], Callable[..., Awaitable[U]]],
) -> Callable[[Iterable[T]], Awaitable[list[U]]]:
    """Async variant of ``map`` for async transformations.

    Args:
        fn: Sync or async transformation function.

    Returns:
        An async function that transforms an iterable.
    """
    uses_index = _accepts_index(fn)
    is_async = asyncio.iscoroutinefunction(fn)

    async def _mapper(collection: Iterable[T]) -> list[U]:
        results: list[U] = []
        for idx, item in enumerate(collection):
            val = await _settle(fn(item, idx) if uses_index else fn(item))
            results.append(val)
        return results

    return _mapper


# -- convenience -------------------------------------------------------------

def map_items(fn: Callable[[T], U]) -> Callable[[Iterable[T]], list[U]]:
    """Map *fn* over elements (no index argument).

    Args:
        fn: Single-argument transformation.

    Returns:
        Curried mapper function.
    """
    return map(fn)


def map_with_index() -> Callable[[Iterable[T]], list[tuple[int, T]]]:
    """Map that returns ``(index, element)`` tuples.

    Returns:
        Curried mapper producing indexed tuples.
    """
    return map(lambda x, i: (i, x))


def map_to_string() -> Callable[[Iterable[Any]], list[str]]:
    """Map all elements to strings."""
    return map(lambda x: str(x))


def map_to_int() -> Callable[[Iterable[Any]], list[int]]:
    """Map all elements to integers (raises on invalid input)."""
    return map(lambda x: int(x))


def map_to_float() -> Callable[[Iterable[Any]], list[float]]:
    """Map all elements to floats."""
    return map(lambda x: float(x))


def map_attribute(attr_name: str) -> Callable[[Iterable[Any]], list[Any]]:
    """Extract *attr_name* from each element (dict key or object attr)."""

    def _mapper(collection: Iterable[Any]) -> list[Any]:
        result: list[Any] = []
        for item in collection:
            try:
                value = item[attr_name] if isinstance(item, dict) else getattr(item, attr_name)
            except (KeyError, AttributeError):
                raise AttributeError(f"Item does not have attribute '{attr_name}'")
            result.append(value)
        return result

    return _mapper


def map_method(method_name: str, *args: Any, **kwargs: Any) -> Callable[[Iterable[Any]], list[Any]]:
    """Call *method_name* on each element."""

    def _mapper(collection: Iterable[Any]) -> list[Any]:
        result: list[Any] = []
        for item in collection:
            try:
                method = getattr(item, method_name)
            except AttributeError:
                raise AttributeError(f"Item does not have method '{method_name}'")
            result.append(method(*args, **kwargs))
        return result

    return _mapper


def map_enumerate(start: int = 0) -> Callable[[Iterable[T]], list[tuple[int, T]]]:
    """Map that returns ``(index + start, element)`` tuples."""
    return map(lambda x, i: (i + start, x))


def map_safe(
    fn: Callable[[T], U],
    default_value: U = None,
) -> Callable[[Iterable[T]], list[U]]:
    """Map *fn* safely, returning *default_value* on errors."""

    def _mapper(collection: Iterable[T]) -> list[U]:
        result: list[U] = []
        for item in collection:
            try:
                result.append(fn(item))
            except Exception:
                result.append(default_value)
        return result

    return _mapper


def map_nested(fn: Callable[[T], U]) -> Callable[[Iterable[Iterable[T]]], list[list[U]]]:
    """Map *fn* over elements of nested collections."""
    inner = map(fn)

    def _mapper(collection: Iterable[Iterable[T]]) -> list[list[U]]:
        return [inner(sub) for sub in collection]

    return _mapper


def chain_maps(
    *mappers: Callable[[Iterable[Any]], list[Any]],
) -> Callable[[Iterable[Any]], list[Any]]:
    """Chain multiple map functions together (applied in order)."""

    def _chained(collection: Iterable[Any]) -> list[Any]:
        result: Any = collection
        for mapper in mappers:
            result = mapper(result)
        return result

    return _chained
