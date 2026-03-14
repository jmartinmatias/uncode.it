"""partial — Partial application.

partial(fn, *fixed_args) -> new callable or immediate result
"""

from __future__ import annotations

import functools
import inspect
from typing import Any, Callable

__all__ = ["partial"]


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


