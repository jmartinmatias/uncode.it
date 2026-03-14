"""tap — Execute a side-effect without changing the value flow.

tap(fn)(x) calls fn(x), ignores fn's return value, and returns x unchanged.
The controlled escape hatch for impurity in a pure pipeline::

    pipe(validate, tap(log), transform, tap(record), send)
"""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable

__all__ = ["tap"]


def tap(fn: Callable[[Any], Any]) -> Callable[[Any], Any]:
    """Return a function that calls fn for its side-effect then returns its argument.

    tap(fn)(x) calls fn(x), discards the return value, and returns x.

    Args:
        fn: A callable invoked purely for its side-effect. Its return value
            is ignored. If fn raises, the exception propagates normally.

    Returns:
        A new callable that passes its argument through unchanged after
        invoking fn on it.
    """
    @wraps(fn)
    def tapped(value: Any) -> Any:
        fn(value)
        return value

    return tapped
