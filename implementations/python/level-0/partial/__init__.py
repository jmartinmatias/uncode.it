"""partial -- Partial application.

``partial(fn, *fixed)`` fixes the leading arguments of *fn* and returns a new
callable waiting for the rest.  When all required arguments are supplied the
original function is called immediately.

Exports:
    partial(fn, *fixed_args)
"""

from __future__ import annotations

import functools
import inspect
from typing import Any, Callable

__all__ = ["partial"]


def _required_arity(fn: Callable[..., Any]) -> int | None:
    """Count required positional parameters.

    Returns ``None`` for variadic or uninspectable signatures.
    """
    try:
        sig = inspect.signature(fn)
    except (ValueError, TypeError):
        return None

    count = 0
    for param in sig.parameters.values():
        if param.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            return None
        if (
            param.default is inspect.Parameter.empty
            and param.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ):
            count += 1
    return count


def partial(fn: Callable[..., Any], *fixed_args: Any) -> Any:
    """Fix leading arguments of *fn*.

    Args:
        fn: The target function.
        *fixed_args: Arguments to fix from the left.

    Returns:
        * *fn* unchanged when no extra arguments are given.
        * The immediate result of ``fn(*fixed_args)`` when all required
          arguments are satisfied.
        * A ``functools.partial`` object otherwise, preserving kwargs
          pass-through and standard introspection.
    """
    if not fixed_args:
        return fn

    arity = _required_arity(fn)
    if arity is not None and len(fixed_args) >= arity:
        return fn(*fixed_args)

    return functools.partial(fn, *fixed_args)
