"""reduce -- Accumulate a collection into a single value.

Curried: ``reduce(reducer, initial)`` returns a function waiting for a
collection.  The reducer receives ``(accumulator, element, index)``.

Exports:
    reduce(reducer, initial_value=_SENTINEL)
    reduce_async(reducer, initial_value=_SENTINEL)
    sum_reducer, count_reducer, group_by_reducer  (convenience)
"""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Awaitable, Callable, Iterable, TypeVar, Union

__all__ = [
    "reduce",
    "reduce_async",
    "sum_reducer",
    "count_reducer",
    "group_by_reducer",
]

A = TypeVar("A")
B = TypeVar("B")

_SENTINEL: object = object()


def _accepts_index(fn: Callable[..., Any], without_index: int = 2) -> bool:
    """True when *fn* cannot be called without the index: it has more required positional
    parameters than the call without it supplies.

    The index is never guessed into an optional parameter. Before 23 Nov 2026 any second
    positional parameter received it, so the index was always passed, so an ordinary two-argument reducer
    (``operator.add``, ``lambda acc, x: acc + x``) raised TypeError, and ``reduce(min)([3, 9, 4])``
    gave 1: the positions were compared along with the values.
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


# -- reduce ------------------------------------------------------------------

def reduce(
    reducer: Callable[[B, A, int], B],
    initial_value: Union[B, object] = _SENTINEL,
) -> Callable[[Iterable[A]], B]:
    """Create a curried reducer for collections.

    Args:
        reducer: ``(accumulator, element, index) -> new_accumulator``.
        initial_value: Starting value (optional).  When omitted, the first
                       element is used.

    Returns:
        A function ``(collection) -> accumulated_result``.

    Raises:
        TypeError: If no *initial_value* and collection is empty.
    """
    has_initial = initial_value is not _SENTINEL
    step = reducer if _accepts_index(reducer) else (lambda acc, item, _idx: reducer(acc, item))  # type: ignore[call-arg]

    def _reduce(collection: Iterable[A]) -> B:
        items = list(collection)

        if has_initial:
            acc: Any = initial_value
            start = 0
        else:
            if not items:
                raise TypeError("reduce() of empty sequence with no initial value")
            if len(items) == 1:
                return items[0]  # type: ignore[return-value]
            acc = items[0]
            start = 1

        for idx in range(start, len(items)):
            acc = step(acc, items[idx], idx)

        return acc

    return _reduce


# -- reduce_async ------------------------------------------------------------

def reduce_async(
    reducer: Union[
        Callable[[B, A, int], B],
        Callable[[B, A, int], Awaitable[B]],
    ],
    initial_value: Union[B, object] = _SENTINEL,
) -> Callable[[Iterable[A]], Awaitable[B]]:
    """Async variant of ``reduce`` -- awaits the reducer sequentially.

    Args:
        reducer: Sync or async reducer function.
        initial_value: Starting value (optional).

    Returns:
        An async function ``(collection) -> accumulated_result``.
    """
    has_initial = initial_value is not _SENTINEL
    step = reducer if _accepts_index(reducer) else (lambda acc, item, _idx: reducer(acc, item))  # type: ignore[call-arg]

    async def _reduce(collection: Iterable[A]) -> B:
        items = list(collection)

        if has_initial:
            acc: Any = initial_value
            start = 0
        else:
            if not items:
                raise TypeError("reduce() of empty sequence with no initial value")
            if len(items) == 1:
                return items[0]  # type: ignore[return-value]
            acc = items[0]
            start = 1

        for idx in range(start, len(items)):
            acc = await _settle(step(acc, items[idx], idx))

        return acc

    return _reduce


# -- convenience factories ---------------------------------------------------

def sum_reducer(initial: int = 0) -> Callable[[Iterable[Any]], int]:
    """Reducer that sums numeric elements."""
    return reduce(lambda acc, x, _i: acc + x, initial)


def count_reducer() -> Callable[[Iterable[Any]], int]:
    """Reducer that counts elements."""
    return reduce(lambda acc, _x, _i: acc + 1, 0)


def group_by_reducer(
    key_fn: Callable[[A], str],
) -> Callable[[Iterable[A]], dict[str, list[A]]]:
    """Reducer that groups elements by *key_fn*.

    Args:
        key_fn: Returns a group key for each element.

    Returns:
        A function ``(collection) -> {key: [elements]}``.
    """

    def _reducer(acc: dict[str, list[A]], item: A, _idx: int) -> dict[str, list[A]]:
        key = key_fn(item)
        acc.setdefault(key, []).append(item)
        return acc

    return reduce(_reducer, {})
