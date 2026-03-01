"""
and — Level 0 Primitive
Logical conjunction with short-circuit evaluation.
"""

from typing import Callable, TypeVar, Union

T = TypeVar("T")


def and_(a: bool, b: Union[bool, Callable[[], bool]]) -> bool:
    """Direct conjunction with short-circuit on first false.

    If a is False, b is never evaluated (even if callable).
    """
    if not a:
        return False
    return b() if callable(b) else b


def and_fn(
    pred1: Callable[[T], bool],
    pred2: Callable[[T], bool],
) -> Callable[[T], bool]:
    """Combine two predicates: both must return True for a given value."""
    return lambda x: pred1(x) and pred2(x)


def and_all(*predicates: Callable[[T], bool]) -> Callable[[T], bool]:
    """N-ary predicate combiner: all predicates must return True.

    Short-circuits at the first False. Empty predicate list returns True
    (vacuous truth).
    """
    def combined(x: T) -> bool:
        for pred in predicates:
            if not pred(x):
                return False
        return True

    return combined
