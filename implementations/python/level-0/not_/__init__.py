"""not_ — Logical negation and predicate inverter.

not_(value) → bool              # direct boolean negation
not_fn(predicate) → predicate   # returns a function that inverts the result

Examples::

    not_(True)         → False
    not_(0)            → True
    not_fn(str.isdigit)("5")  → False
    not_fn(str.isdigit)("x")  → True
"""

from __future__ import annotations

from functools import wraps
from typing import Any, Callable

__all__ = ["not_", "not_fn"]


def not_(value: Any) -> bool:
    """Return the boolean negation of *value*.

    not_(True)  → False
    not_(False) → True
    not_(0)     → True
    not_("hi")  → False

    Args:
        value: Any value.

    Returns:
        ``True`` if *value* is falsy, ``False`` if *value* is truthy.
    """
    return not bool(value)


def not_fn(predicate: Callable[..., Any]) -> Callable[..., bool]:
    """Return a new predicate that inverts the result of *predicate*.

    not_fn(pred)(x) ≡ not_(pred(x))

    Double negation is transparent:
        not_fn(not_fn(pred))(x) ≡ pred(x)

    Args:
        predicate: A callable that returns a truthy/falsy value.

    Returns:
        A new callable with the same signature that returns the boolean
        opposite of the original predicate.
    """
    @wraps(predicate)
    def negated(*args: Any, **kwargs: Any) -> bool:
        return not bool(predicate(*args, **kwargs))

    return negated
