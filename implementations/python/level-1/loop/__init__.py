"""loop -- Composable iteration primitives.

Functional wrappers for transform, filter, accumulate, and iterate-until
patterns.  All functions are curried (return a function waiting for the
collection) and never mutate their inputs.

Exports:
    map_over(fn)                      Transform each element.
    filter_by(pred)                   Keep matching elements.
    reduce_into(reducer, initial)     Fold to a single value.
    iterate_until(step, done, max)    Repeat until done or max_iter.
    map_over_async, filter_by_async, reduce_into_async  Async variants.
    map_with_filter, take_while, drop_while  Convenience helpers.
"""

from __future__ import annotations

import asyncio
import inspect
from typing import Any, Awaitable, Callable, Iterable, Optional, TypeVar, Union

__all__ = [
    "map_over",
    "filter_by",
    "reduce_into",
    "iterate_until",
    "iterate_until_report",
    "map_over_async",
    "filter_by_async",
    "reduce_into_async",
    "map_with_filter",
    "take_while",
    "drop_while",
]

T = TypeVar("T")
U = TypeVar("U")


# -- helpers ----------------------------------------------------------------

def _indexed(fn: Callable[..., Any], without_index: int) -> Callable[..., Any]:
    """*fn* as a function that always takes the index last.

    The index is handed over only to a function that requires it (more required positional
    parameters than the call without it supplies). Before 23 Nov 2026 it was always passed, so
    the spec's own first examples failed: ``map_over(lambda x: x * 2)`` raised TypeError.
    """
    try:
        params = inspect.signature(fn).parameters.values()
        required = [
            p for p in params
            if p.kind in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD)
            and p.default is inspect.Parameter.empty
        ]
        wants_index = len(required) > without_index
    except (ValueError, TypeError):
        wants_index = False
    if wants_index:
        return fn
    return lambda *args: fn(*args[:without_index])


async def _settle(value: Any) -> Any:
    """Await whatever came back if it can be awaited: a plain function that returns a coroutine
    (lambda x: fetch(x)) used to have its un-run coroutine taken as the answer."""
    if inspect.isawaitable(value):
        return await value
    return value


# -- core primitives ---------------------------------------------------------

def map_over(fn: Callable[[T, int], U]) -> Callable[[Iterable[T]], list[U]]:
    """Apply *fn(item, index)* to each element, returning a new list.

    Args:
        fn: Transformation receiving ``(element, index)``.

    Returns:
        Curried function that transforms iterables.
    """

    call = _indexed(fn, 1)

    def _mapper(items: Iterable[T]) -> list[U]:
        return [call(item, idx) for idx, item in enumerate(items)]

    return _mapper


def filter_by(predicate: Callable[[T, int], bool]) -> Callable[[Iterable[T]], list[T]]:
    """Keep elements where ``predicate(item, index)`` is truthy.

    Args:
        predicate: Test receiving ``(element, index)``.

    Returns:
        Curried filter function.
    """

    call = _indexed(predicate, 1)

    def _filterer(items: Iterable[T]) -> list[T]:
        return [item for idx, item in enumerate(items) if call(item, idx)]

    return _filterer


def reduce_into(
    reducer: Callable[[U, T, int], U],
    initial: U,
) -> Callable[[Iterable[T]], U]:
    """Fold a collection into a single value.

    Args:
        reducer: ``(accumulator, element, index) -> new_accumulator``.
        initial: Starting accumulator value.

    Returns:
        Curried reducer function.
    """

    call = _indexed(reducer, 2)

    def _reducer(items: Iterable[T]) -> U:
        acc = initial
        for idx, item in enumerate(items):
            acc = call(acc, item, idx)
        return acc

    return _reducer


def iterate_until(
    step: Callable[[T], T],
    done: Callable[[T], bool],
    max_iter: int = 10_000,
) -> Callable[[T], T]:
    """Repeatedly apply *step* until *done* returns True or *max_iter* is hit.

    Args:
        step: State transition function.
        done: Termination predicate.
        max_iter: Safety limit to prevent infinite loops.

    Returns:
        A function ``(initial_state) -> final_state``.
    """

    def _iterator(initial: T) -> T:
        state = initial
        for _ in range(max_iter):
            if done(state):
                break
            state = step(state)
        return state

    return _iterator


# -- async variants ----------------------------------------------------------

def iterate_until_report(
    step: Callable[[T], T],
    done: Callable[[T], bool],
    max_iter: int = 10_000,
) -> Callable[[T], dict[str, Any]]:
    """Like ``iterate_until``, and also says how it ended.

    Returns ``{"state": ..., "done": bool, "steps": int}``. ``done`` is False exactly when the
    limit stopped it: ``iterate_until`` alone cannot tell "finished" from "gave up".
    """
    limit = max(0, int(max_iter))

    def _iterator(initial: T) -> dict[str, Any]:
        state, steps = initial, 0
        while steps < limit and not done(state):
            state = step(state)
            steps += 1
        return {"state": state, "done": bool(done(state)), "steps": steps}

    return _iterator


def map_over_async(
    fn: Union[Callable[[T, int], U], Callable[[T, int], Awaitable[U]]],
) -> Callable[[Iterable[T]], Awaitable[list[U]]]:
    """Async variant of ``map_over``."""
    call = _indexed(fn, 1)

    async def _mapper(items: Iterable[T]) -> list[U]:
        results: list[U] = []
        for idx, item in enumerate(items):
            result = await _settle(call(item, idx))
            results.append(result)
        return results

    return _mapper


def filter_by_async(
    predicate: Union[Callable[[T, int], bool], Callable[[T, int], Awaitable[bool]]],
) -> Callable[[Iterable[T]], Awaitable[list[T]]]:
    """Async variant of ``filter_by``."""
    call = _indexed(predicate, 1)

    async def _filterer(items: Iterable[T]) -> list[T]:
        results: list[T] = []
        for idx, item in enumerate(items):
            match = await _settle(call(item, idx))
            if match:
                results.append(item)
        return results

    return _filterer


def reduce_into_async(
    reducer: Union[Callable[[U, T, int], U], Callable[[U, T, int], Awaitable[U]]],
    initial: U,
) -> Callable[[Iterable[T]], Awaitable[U]]:
    """Async variant of ``reduce_into``."""
    call = _indexed(reducer, 2)

    async def _reducer(items: Iterable[T]) -> U:
        acc = initial
        for idx, item in enumerate(items):
            acc = await _settle(call(acc, item, idx))
        return acc

    return _reducer


# -- convenience helpers -----------------------------------------------------

def map_with_filter(
    transform: Callable[[T, int], Optional[U]],
) -> Callable[[Iterable[T]], list[U]]:
    """Transform and filter in one pass (return ``None`` to skip).

    Args:
        transform: Returns transformed value or None to exclude.

    Returns:
        Curried transform-and-filter function.
    """

    def _transform_filter(items: Iterable[T]) -> list[U]:
        return [
            result
            for idx, item in enumerate(items)
            if (result := transform(item, idx)) is not None
        ]

    return _transform_filter


def take_while(
    predicate: Callable[[T, int], bool],
) -> Callable[[Iterable[T]], list[T]]:
    """Take elements while *predicate* is True, stop at first False.

    Args:
        predicate: Test receiving ``(element, index)``.

    Returns:
        Curried take-while function.
    """

    def _taker(items: Iterable[T]) -> list[T]:
        results: list[T] = []
        for idx, item in enumerate(items):
            if not predicate(item, idx):
                break
            results.append(item)
        return results

    return _taker


def drop_while(
    predicate: Callable[[T, int], bool],
) -> Callable[[Iterable[T]], list[T]]:
    """Drop elements while *predicate* is True, keep the rest.

    Args:
        predicate: Test receiving ``(element, index)``.

    Returns:
        Curried drop-while function.
    """

    def _dropper(items: Iterable[T]) -> list[T]:
        results: list[T] = []
        dropping = True
        for idx, item in enumerate(items):
            if dropping and predicate(item, idx):
                continue
            dropping = False
            results.append(item)
        return results

    return _dropper
