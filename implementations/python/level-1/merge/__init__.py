"""
Merge primitive.

Combine two or more values into one. Deep merge for dicts, concatenation for lists,
composition for functions. The fundamental "combine" primitive.
"""

from typing import TypeVar, Union, Callable, Any, Optional
import copy

T = TypeVar('T')

_SENTINEL = object()


def _deep_merge(base: dict, override: dict) -> dict:
    """
    Recursively deep-merge two dicts. Right wins on conflict.
    Arrays within objects are replaced, not merged.
    """
    result = dict(base)
    for key, value in override.items():
        if (
            key in result
            and isinstance(result[key], dict)
            and isinstance(value, dict)
        ):
            result[key] = _deep_merge(result[key], value)
        else:
            # Right wins — arrays are REPLACED, not merged.
            # deepcopy ensures the merged result shares no references with inputs.
            result[key] = copy.deepcopy(value)
    return result


def merge(*args: Any) -> Any:
    """
    Combine two or more values into one.

    - Dicts: deep merge, right wins on conflict, arrays within objects are replaced
    - Lists: concatenation in order
    - Curried form: merge(a) returns a function waiting for b
    - None/null inputs are treated as empty (skipped)
    - Mismatched types raise TypeError

    Args:
        *args: Values to merge. With one argument, returns curried function.

    Returns:
        Merged value (or curried function when called with a single argument).

    Raises:
        TypeError: If types are incompatible (e.g., dict + list).

    Example:
        >>> merge({'a': 1}, {'b': 2})
        {'a': 1, 'b': 2}

        >>> merge([1, 2], [3, 4])
        [1, 2, 3, 4]

        >>> merge({'x': {'y': 1}}, {'x': {'z': 2}})
        {'x': {'y': 1, 'z': 2}}

        >>> # Curried form
        >>> merge_with_defaults = merge({'debug': False})
        >>> merge_with_defaults({'debug': True, 'name': 'test'})
        {'debug': True, 'name': 'test'}
    """
    # Curried form: single argument returns a function waiting for next
    if len(args) == 1:
        a = args[0]
        def curried(b: Any) -> Any:
            return merge(a, b)
        return curried

    if len(args) == 0:
        raise TypeError("merge() requires at least one argument")

    # Filter out None values
    valid_args = [a for a in args if a is not None]

    if len(valid_args) == 0:
        return None

    if len(valid_args) == 1:
        return copy.deepcopy(valid_args[0])

    # Apply left-to-right: merge(a, b, c) = merge(merge(a, b), c)
    result = valid_args[0]
    for arg in valid_args[1:]:
        result = _merge_two(result, arg)

    return result


def _merge_two(a: Any, b: Any) -> Any:
    """Merge exactly two values. Handles type checking."""
    # Both dicts
    if isinstance(a, dict) and isinstance(b, dict):
        return _deep_merge(a, b)

    # Both lists
    if isinstance(a, list) and isinstance(b, list):
        return a + b

    # Type mismatch (e.g. dict + list)
    if type(a) != type(b) and not (a is None or b is None):
        # Check for incompatible structural types
        a_structural = isinstance(a, (dict, list))
        b_structural = isinstance(b, (dict, list))
        if a_structural or b_structural:
            raise TypeError(
                f"Cannot merge incompatible types: {type(a).__name__} and {type(b).__name__}"
            )

    # For other types (primitives), right wins
    return copy.deepcopy(b)


def merge_with(
    strategy: Callable[[Any, Any, str], Any]
) -> Callable[[dict, dict], dict]:
    """
    Merge with a custom conflict resolution strategy.

    Args:
        strategy: Function(left_value, right_value, key) → merged_value
                  Called when both dicts have the same key.

    Returns:
        Function that merges two dicts using the custom strategy.

    Example:
        >>> # Strategy: keep the larger value on conflict
        >>> keep_max = merge_with(lambda a, b, k: max(a, b))
        >>> keep_max({'score': 10, 'level': 2}, {'score': 5, 'level': 3})
        {'score': 10, 'level': 3}
    """
    def merger(a: dict, b: dict) -> dict:
        if not isinstance(a, dict) or not isinstance(b, dict):
            raise TypeError("merge_with requires two dicts")
        result = dict(a)
        for key, b_val in b.items():
            if key in result:
                result[key] = strategy(result[key], b_val, key)
            else:
                result[key] = copy.deepcopy(b_val)
        return result

    return merger


__all__ = [
    'merge',
    'merge_with',
]
