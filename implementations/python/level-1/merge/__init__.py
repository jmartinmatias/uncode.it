"""merge -- Combine two or more values into one.

Deep merge for dicts, concatenation for lists.  Right wins on conflict.
Arrays within dicts are replaced, not merged.

Exports:
    merge(*args)
    merge_with(strategy)
"""

from __future__ import annotations

import copy
from typing import Any, Callable

__all__ = ["merge", "merge_with"]


# -- deep merge helper -------------------------------------------------------

def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge two dicts (right wins, arrays replaced)."""
    # A deep copy of the base: the result shares nothing with either input, so changing it later
    # never changes what was passed in. (dict(base) was a shallow copy: nested dicts and lists of
    # the first input were shared with the result.)
    result = copy.deepcopy(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def _merge_two(a: Any, b: Any) -> Any:
    """Merge exactly two non-None values."""
    if isinstance(a, dict) and isinstance(b, dict):
        return _deep_merge(a, b)

    if isinstance(a, list) and isinstance(b, list):
        return copy.deepcopy(a) + copy.deepcopy(b)

    # Mismatched structural types are an error.
    if (isinstance(a, (dict, list)) or isinstance(b, (dict, list))) and type(a) is not type(b):
        raise TypeError(
            f"Cannot merge incompatible types: {type(a).__name__} and {type(b).__name__}"
        )

    # Neither a dict nor a list: merge is not defined for it. Before 23 Nov 2026 the right value
    # silently won (merge(1, 2) gave 2), where TypeScript and Go refuse.
    raise TypeError(
        f"Cannot merge {type(a).__name__} and {type(b).__name__}: merge takes dicts or lists"
    )


# -- merge -------------------------------------------------------------------

def merge(*args: Any) -> Any:
    """Combine values: deep-merge dicts, concatenate lists.

    Curried when called with a single argument.  ``None`` inputs are skipped.

    Args:
        *args: Values to merge (left to right).

    Returns:
        The merged result, or a curried function when given one argument.

    Raises:
        TypeError: On zero arguments or incompatible types.
    """
    if not args:
        raise TypeError("merge() requires at least one argument")

    if len(args) == 1:
        first = args[0]

        def _curried(b: Any) -> Any:
            return merge(first, b)

        return _curried

    valid = [a for a in args if a is not None]

    if not valid:
        return None

    if len(valid) == 1:
        return copy.deepcopy(valid[0])

    result = valid[0]
    for arg in valid[1:]:
        result = _merge_two(result, arg)
    return result


# -- merge_with --------------------------------------------------------------

def merge_with(
    strategy: Callable[[Any, Any, str], Any],
) -> Callable[[dict[str, Any], dict[str, Any]], dict[str, Any]]:
    """Merge two dicts with a custom conflict-resolution *strategy*.

    Args:
        strategy: ``(left_val, right_val, key) -> merged_val``.

    Returns:
        A function that merges two dicts using the strategy.
    """

    def _merger(a: dict[str, Any], b: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(a, dict) or not isinstance(b, dict):
            raise TypeError("merge_with requires two dicts")
        result = dict(a)
        for key, b_val in b.items():
            if key in result:
                result[key] = strategy(result[key], b_val, key)
            else:
                result[key] = copy.deepcopy(b_val)
        return result

    return _merger
