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

__all__ = ["curry"]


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

    - **arity == 0**: ``fn()`` is called immediately and its return value is
      returned.  This follows the spec: a nullary function has no arguments to
      curry, so the only meaningful action is to invoke it.  Variadic functions
      (``*args``/``**kwargs``) are also treated as zero-arity because their
      required parameter count is zero.
    - **arity == 1**: ``fn`` is returned as-is (already unary).
    - Extra arguments beyond the required arity are silently ignored.

    Args:
        fn: The function to curry. Its required arity determines when
            the original function is called.

    Returns:
        A curried callable (or ``fn`` itself if arity is 1), or the immediate
        result of ``fn()`` if arity is 0.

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

    # Zero-arity: call immediately per spec (no currying needed).
    # See docstring above for rationale.
    if arity == 0:
        return fn()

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
            """Partially-applied curried form waiting for more arguments."""
            return _curried(*collected, *more)

        return _waiting

    return _curried
