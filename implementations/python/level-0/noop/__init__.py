"""
noop — The "do nothing" function for uncode.it.

Accepts any number of arguments, ignores them all, returns None.
The zero element of side-effect composition.
"""

from __future__ import annotations

from typing import Any

__all__ = ["noop"]


def noop(*args: Any, **kwargs: Any) -> None:
    """Accept any arguments and do nothing.

    Args:
        *args: Any positional arguments (ignored).
        **kwargs: Any keyword arguments (ignored).

    Returns:
        None
    """
    return None
