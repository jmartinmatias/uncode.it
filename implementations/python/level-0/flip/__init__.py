"""flip -- Reverse the first two arguments of a function.

``flip(fn)(b, a)`` is equivalent to ``fn(a, b)``.

Also supports curried usage::

    flip(fn)(b)(a)  ->  fn(a, b)

Double-flip restores original argument order::

    flip(flip(fn))(a, b) == fn(a, b)
"""

from __future__ import annotations

import functools
from typing import Any, Callable

__all__ = ["flip"]

_MISSING: Any = object()


def flip(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Return a new callable with its first two arguments swapped.

    Args:
        fn: A callable accepting at least two positional arguments.

    Returns:
        A callable where the first two argument positions are reversed.
    """

    @functools.wraps(fn)
    def _flipped(b: Any, a: Any = _MISSING, /, *args: Any, **kwargs: Any) -> Any:
        if a is _MISSING:
            # Curried path: return a function waiting for *a*.
            @functools.wraps(fn)
            def _waiting(a_val: Any, *extra: Any, **kw: Any) -> Any:
                return fn(a_val, b, *extra, **kw)

            return _waiting
        return fn(a, b, *args, **kwargs)

    return _flipped
