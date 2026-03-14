"""flip — Reverse the argument order of a two-argument function.

flip(fn)(b, a) == fn(a, b)

Supports both eager two-argument calling and curried one-argument calling::

    flip(fn)(b, a)  → fn(a, b)
    flip(fn)(b)(a)  → fn(a, b)
"""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable

__all__ = ["flip"]

_MISSING = object()


def flip(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Return a new callable with its first two arguments swapped.

    flip(fn)(b, a) == fn(a, b)

    Also supports curried usage so that flip works seamlessly with curried
    functions:

        flip(fn)(b)(a) == fn(a, b)

    Double application restores the original argument order:

        flip(flip(fn))(a, b) == fn(a, b)

    Args:
        fn: A callable that accepts at least two positional arguments.

    Returns:
        A new callable with the first two argument positions swapped.
    """
    @wraps(fn)
    def flipped(b: Any, a: Any = _MISSING, *args: Any, **kwargs: Any) -> Any:
        if a is _MISSING:
            # Curried usage: flip(fn)(b) returns a function waiting for a.
            @wraps(fn)
            def curried(a_val: Any, *extra: Any, **kw: Any) -> Any:
                return fn(a_val, b, *extra, **kw)
            return curried
        return fn(a, b, *args, **kwargs)

    return flipped
