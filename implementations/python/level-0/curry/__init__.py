"""curry -- Transform a multi-argument function into a chain of single-argument functions.

``curry(fn)`` returns a curried callable that accepts arguments one at a time
(or in groups).  Once enough arguments have been collected (matching *fn*'s
required arity), the original function is called.

Special cases:
    * arity == 0 -- ``fn()`` is called immediately (nothing to curry).
    * arity == 1 -- ``fn`` is returned as-is (already unary).
    * Extra arguments beyond the required arity are silently ignored.
"""

from __future__ import annotations

import functools
import inspect
from typing import Any, Callable

__all__ = ["curry"]


def _required_arity(fn: Callable[..., Any]) -> int:
    """Return the number of required positional parameters for *fn*.

    Returns 0 for variadic or uninspectable signatures.
    """
    try:
        sig = inspect.signature(fn)
    except (ValueError, TypeError):
        return 0

    count = 0
    for param in sig.parameters.values():
        if param.kind in (
            inspect.Parameter.VAR_POSITIONAL,
            inspect.Parameter.VAR_KEYWORD,
        ):
            return 0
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


def curry(fn: Callable[..., Any]) -> Any:
    """Return an auto-curried version of *fn*.

    Args:
        fn: The function to curry.

    Returns:
        A curried callable, *fn* itself when arity is 1, or the immediate
        result of ``fn()`` when arity is 0.

    Examples:
        >>> def add(a, b): return a + b
        >>> curry(add)(5)(3)
        8
        >>> curry(add)(5, 3)
        8
    """
    arity = _required_arity(fn)

    if arity == 0:
        return fn()

    if arity == 1:
        return fn

    def _make_curried(collected: tuple[Any, ...]) -> Callable[..., Any]:
        remaining = arity - len(collected)

        @functools.wraps(fn)
        def _curried(*args: Any) -> Any:
            all_args = collected + args[:arity - len(collected)]
            if len(all_args) >= arity:
                return fn(*all_args[:arity])
            return _make_curried(all_args)

        return _curried

    return _make_curried(())
