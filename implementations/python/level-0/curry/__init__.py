"""curry — Transform a multi-argument function into a chain of single-argument functions.

curry(fn) → curriedFn

Where *curriedFn* accepts arguments one at a time (or in groups). Once enough
arguments have been collected (matching fn's required arity), the original
function is called. Extra arguments beyond the required arity are ignored.
"""

from __future__ import annotations

import functools
import inspect
from typing import Any, Callable


def _required_arity(fn: Callable) -> int:
    """Return the number of required positional parameters for *fn*.

    Returns 0 for functions with no required parameters or unknown signatures.
    """
    try:
        sig = inspect.signature(fn)
    except (ValueError, TypeError):
        return 0

    count = 0
    for p in sig.parameters.values():
        if p.kind in (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD):
            # Variadic — treat as 0 required (call immediately)
            return 0
        if (
            p.default is inspect.Parameter.empty
            and p.kind in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ):
            count += 1
    return count


def curry(fn: Callable) -> Callable:
    """Return an auto-curried version of *fn*.

    Transforms a multi-argument function into a chain of single-argument
    functions. Arguments may be supplied one at a time or in groups.

    Special cases:
    - arity == 0: calls fn() immediately and returns the result
    - arity == 1: returns fn as-is (already unary)
    - Extra arguments beyond the required arity are ignored

    Args:
        fn: The function to curry. Its required arity determines when
            the original function is called.

    Returns:
        A curried callable, or the immediate result if arity is 0.

    Examples:
        >>> def add(a, b): return a + b
        >>> curry(add)(5)(3)
        8
        >>> curry(add)(5, 3)   # batch shorthand
        8
        >>> def greet(a, b, c): return f"{a} {b} {c}"
        >>> curry(greet)("hello")("world")("!")
        'hello world !'
    """
    arity = _required_arity(fn)

    # Zero-arity: call immediately
    if arity == 0:
        return fn()  # type: ignore[return-value]

    # Unary: already in curried form
    if arity == 1:
        return fn

    @functools.wraps(fn)
    def _curried(*args: Any) -> Any:
        # Truncate extra args beyond required arity (spec: extra args ignored)
        collected = args[:arity]

        if len(collected) >= arity:
            return fn(*collected)

        remaining = arity - len(collected)

        @functools.wraps(fn)
        def _waiting(*more: Any) -> Any:
            return _curried(*collected, *more)

        # Expose remaining arity for introspection
        _waiting.__doc__ = f"Waiting for {remaining} more argument(s)."
        return _waiting

    return _curried
