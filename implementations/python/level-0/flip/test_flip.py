"""
flip — pytest test suite

Tests derived from SPEC.md. Covers:
  flip          — basic two-argument swap
  flip(flip)    — double flip restores original order
  curried usage — flip(fn)(b)(a) == fn(a, b)
  composability — use with partial, filter, map
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "flip_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

flip = _mod.flip


# ===========================================================================
# Basic two-argument swap
# ===========================================================================

def test_flip_swaps_two_args():
    def subtract(a, b):
        return a - b

    assert flip(subtract)(10, 3) == -7  # fn(3, 10) = 3 - 10


def test_flip_subtract_original():
    def subtract(a, b):
        return a - b

    assert subtract(10, 3) == 7
    assert flip(subtract)(10, 3) == -7


def test_flip_division():
    def divide(a, b):
        return a / b

    assert flip(divide)(4, 20) == pytest.approx(5.0)  # 20 / 4


def test_flip_concat():
    def concat(a, b):
        return a + b

    assert flip(concat)("world", "hello") == "helloworld"


def test_flip_list_extend():
    def prepend(head, tail):
        return [head] + tail

    assert flip(prepend)([2, 3], 1) == [1, 2, 3]


def test_flip_with_strings():
    def fmt(template, value):
        return template.format(value)

    assert flip(fmt)("Alice", "Hello, {}!") == "Hello, Alice!"


# ===========================================================================
# flip(flip(fn)) = fn — double flip restores original
# ===========================================================================

def test_double_flip_restores_order():
    def subtract(a, b):
        return a - b

    assert flip(flip(subtract))(10, 3) == 7  # fn(10, 3) = 10 - 3


def test_double_flip_equals_original_result():
    def fn(a, b):
        return (a, b)

    assert flip(flip(fn))(1, 2) == fn(1, 2)


def test_double_flip_various_values():
    def fn(a, b):
        return a ** b

    for a, b in [(2, 3), (5, 2), (10, 0)]:
        assert flip(flip(fn))(a, b) == fn(a, b)


# ===========================================================================
# Curried usage: flip(fn)(b)(a) == fn(a, b)
# ===========================================================================

def test_flip_curried_single_arg_returns_callable():
    def subtract(a, b):
        return a - b

    partial_fn = flip(subtract)(10)
    assert callable(partial_fn)


def test_flip_curried_two_step_call():
    def subtract(a, b):
        return a - b

    # flip(subtract)(10)(3) == subtract(3, 10) == 3 - 10 == -7
    assert flip(subtract)(10)(3) == -7


def test_flip_curried_concat():
    def concat(a, b):
        return a + b

    assert flip(concat)("world")("hello") == "helloworld"


def test_flip_curried_with_curried_fn():
    """flip(curry(fn))(b)(a) = fn(a, b) — spec curried compatibility.

    A properly curried function can be called with (a, b) or (a)(b).
    flip wraps it so flip(curry_fn)(b)(a) = curry_fn(a, b) = fn(a, b).
    """
    from functools import partial

    def add(a, b):
        return a + b

    # Simulate curry: supports both add(a, b) and add(a)(b)
    def curry_add(a, b=None):
        if b is None:
            return partial(add, a)
        return add(a, b)

    # flip(curry_add)(b)(a) = curry_add(a, b) = add(a, b)
    # flip(curry_add)(5)(3) = curry_add(3, 5) = add(3, 5) = 8
    assert flip(curry_add)(5)(3) == 8


def test_flip_curried_triple_call_chain():
    def subtract(a, b):
        return a - b

    # Build flipped step by step to confirm composability
    flipped_sub = flip(subtract)
    partial_b10 = flipped_sub(10)
    result = partial_b10(3)
    assert result == subtract(3, 10)


# ===========================================================================
# Preserves all other behaviour of fn
# ===========================================================================

def test_flip_preserves_kwargs():
    def fn(a, b, *, sep=" "):
        return f"{a}{sep}{b}"

    assert flip(fn)("world", "hello", sep=", ") == "hello, world"


def test_flip_preserves_extra_positional_args():
    def fn(a, b, c):
        return (a, b, c)

    assert flip(fn)(2, 1, 3) == (1, 2, 3)


def test_flip_preserves_return_value_type():
    def fn(a, b):
        return {"a": a, "b": b}

    result = flip(fn)("second", "first")
    assert result == {"a": "first", "b": "second"}


def test_flip_with_none_args():
    def fn(a, b):
        return (a, b)

    assert flip(fn)(None, 42) == (42, None)


def test_flip_with_bool_args():
    def fn(a, b):
        return (a, b)

    assert flip(fn)(False, True) == (True, False)


# ===========================================================================
# Composability with functools.partial and higher-order functions
# ===========================================================================

def test_flip_used_with_partial_for_map():
    """Apply a fixed value to many functions via flip."""
    from functools import partial

    def power(base, exp):
        return base ** exp

    # flip(power)(exp)(base) = power(base, exp)
    square = flip(power)(2)   # base ** 2
    cube = flip(power)(3)     # base ** 3

    assert list(map(square, [1, 2, 3, 4])) == [1, 4, 9, 16]
    assert list(map(cube, [1, 2, 3])) == [1, 8, 27]


def test_flip_enables_filter_pipeline():
    def gte(value, threshold):
        return value >= threshold

    at_least_5 = flip(gte)(5)  # flip(gte)(5)(x) = gte(x, 5) = x >= 5
    result = list(filter(at_least_5, [3, 5, 7, 2, 8]))
    assert result == [5, 7, 8]


def test_flip_chained_with_map():
    def subtract(b, a):
        return a - b

    # flip(subtract)(10)(x) = subtract(x, 10) = 10 - x
    subtract_from_10 = flip(subtract)(10)
    assert list(map(subtract_from_10, [1, 2, 3])) == [9, 8, 7]


# ===========================================================================
# Edge cases
# ===========================================================================

def test_flip_identity_args():
    def fn(a, b):
        return (a, b)

    assert flip(fn)(1, 1) == (1, 1)


def test_flip_returns_callable():
    def fn(a, b):
        return a + b

    assert callable(flip(fn))


def test_flip_of_lambda():
    flipped = flip(lambda a, b: a - b)
    assert flipped(3, 10) == 7  # 10 - 3


def test_flip_preserves_wraps_name():
    def my_func(a, b):
        return a + b

    assert flip(my_func).__name__ == "my_func"


def test_flip_preserves_wraps_doc():
    def my_func(a, b):
        """My docstring."""
        return a + b

    assert "My docstring" in (flip(my_func).__doc__ or "")
