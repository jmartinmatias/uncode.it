"""identity — Return the input value unchanged.

identity(x) → x

The zero element of function composition::

    compose(identity, f) ≡ f
    compose(f, identity) ≡ f
"""

from __future__ import annotations

from typing import TypeVar

__all__ = ["identity"]

T = TypeVar("T")


def identity(x: T) -> T:
    """Return *x* unchanged.

    Works with any type. ``identity(identity)`` returns ``identity``.

    Args:
        x: Any value.

    Returns:
        *x* unmodified.
    """
    return x
