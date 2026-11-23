"""
Join (fan-in) primitive.

Combine multiple values (typically from a split) into one result using a joiner function.
The "merge point" primitive. Inverse of split.
"""

from typing import TypeVar, Callable, List, Any, Tuple

A = TypeVar('A')
B = TypeVar('B')


def join(joiner: Callable[..., B]) -> Callable[[List[Any]], B]:
    """
    Fan-in: spread an array of values as positional arguments to a joiner function.

    Args:
        joiner: Function that receives values as positional arguments.

    Returns:
        Function that accepts a list/tuple of values and returns joiner(*values).

    Raises:
        Exception: Re-raises any exception from joiner.

    Example:
        >>> add = join(lambda a, b: a + b)
        >>> add([3, 4])
        7

        >>> # Pair with split for fan-out/fan-in
        >>> from split import split
        >>> from pipe import pipe
        >>> pipeline = pipe(
        ...     split(lambda x: x * 2, lambda x: x * 3),
        ...     join(lambda a, b: a + b),
        ... )
        >>> pipeline(5)  # (5*2) + (5*3) = 10 + 15 = 25
        25
    """
    def fanin(values: List[Any]) -> B:
        # The values must be a list or a tuple. A string would otherwise be taken as a list of its
        # characters, and a dict as a list of its keys.
        if not isinstance(values, (list, tuple)):
            raise TypeError(f"join: the values must be a list or a tuple, not {type(values).__name__}")
        return joiner(*values)

    return fanin


__all__ = [
    'join',
]
