"""partial — Partial application and auto-currying.

partial(fn, *fixed_args) → new callable or immediate result
curry(fn)                → auto-curried version of fn
"""

from __future__ import annotations

import functools
import inspect
from typing import Any, Callable


def _required_arity(fn: Callable) -> int | None:
    """Count required positional parameters; None if variadic or signature unknown."""
    try:
        sig = inspect.signature(fn)
    except (ValueError, TypeError):
        return None

    count = 0
    for p in sig.parameters.values():
        if p.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            return None
        if (
            p.default is inspect.Parameter.empty
            and p.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ):
            count += 1
    return count


def partial(fn: Callable, *fixed_args: Any) -> Any:
    """Fix some arguments of *fn*, returning a new callable or an immediate result.

    partial(fn)             → fn unchanged
    partial(fn, a)          → callable(*remaining) → fn(a, *remaining)
    partial(fn, a, b, ...)  → fn(a, b, …) when all required args are supplied,
                               else a new callable waiting for the rest
    """
    if not fixed_args:
        return fn

    arity = _required_arity(fn)
    if arity is not None and len(fixed_args) >= arity:
        return fn(*fixed_args)

    return functools.partial(fn, *fixed_args)


def curry(fn: Callable) -> Callable:
    """Return an auto-curried version of *fn*.

    Collects arguments one call at a time (or in batches) until all required
    positional parameters are satisfied, then invokes *fn*.

    curry(add)(5)(3)   == 8   # one at a time
    curry(add)(5, 3)   == 8   # batch shorthand still works
    """
    arity = _required_arity(fn)
    if arity is None or arity <= 1:
        return fn

    @functools.wraps(fn)
    def _curried(*args: Any) -> Any:
        if len(args) >= arity:
            return fn(*args)

        @functools.wraps(fn)
        def _waiting(*more: Any) -> Any:
            return _curried(*args, *more)

        return _waiting

    return _curried
