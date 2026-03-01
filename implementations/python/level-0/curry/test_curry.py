"""
curry — pytest test suite

Tests derived from SPEC.md. Covers:
  curry — auto-curried function supporting one-at-a-time and batch application,
          with special handling for 0-arity, 1-arity, and extra arguments.
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "curry_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

curry = _mod.curry


# ===========================================================================
# Helpers
# ===========================================================================

def add(a, b):
    return a + b


def multiply(a, b):
    return a * b


def three_sum(a, b, c):
    return a + b + c


def subtract(a, b):
    return a - b


def concat(a, b):
    return a + b


# ===========================================================================
# curry — returns callable
# ===========================================================================

def test_curry_returns_callable():
    assert callable(curry(add))


def test_curry_result_is_callable_after_partial():
    assert callable(curry(add)(5))


def test_curry_three_arg_partial_is_callable():
    assert callable(curry(three_sum)(1))
    assert callable(curry(three_sum)(1)(2))


# ===========================================================================
# curry — one argument at a time
# ===========================================================================

def test_curry_binary_one_at_a_time():
    assert curry(add)(5)(3) == 8


def test_curry_binary_multiply():
    assert curry(multiply)(4)(5) == 20


def test_curry_three_arg_one_at_a_time():
    assert curry(three_sum)(1)(2)(3) == 6


def test_curry_subtract():
    assert curry(subtract)(10)(3) == 7


def test_curry_string_concat():
    assert curry(concat)("hello ")("world") == "hello world"


@pytest.mark.parametrize("a,b,expected", [
    (1, 2, 3),
    (0, 0, 0),
    (-5, 5, 0),
    (100, 200, 300),
])
def test_curry_binary_parametrized(a, b, expected):
    assert curry(add)(a)(b) == expected


# ===========================================================================
# curry — batch (multi-arg) application
# ===========================================================================

def test_curry_batch_all_at_once():
    assert curry(add)(5, 3) == 8


def test_curry_batch_three_arg_all_at_once():
    assert curry(three_sum)(1, 2, 3) == 6


def test_curry_batch_partial_then_single():
    step = curry(three_sum)(1, 2)
    assert callable(step)
    assert step(3) == 6


def test_curry_batch_and_one_at_a_time_same_result():
    # curry(f)(a, b) === curry(f)(a)(b)
    for a, b in [(1, 2), (5, 3), (0, 100)]:
        assert curry(add)(a, b) == curry(add)(a)(b)


def test_curry_batch_partial_for_three_args():
    # curry(f)(a)(b, c) === curry(f)(a)(b)(c)
    assert curry(three_sum)(1)(2, 3) == curry(three_sum)(1)(2)(3)


# ===========================================================================
# curry — extra arguments are ignored
# ===========================================================================

def test_curry_ignores_extra_args_binary():
    # add needs 2 args; extra 3rd arg is ignored
    assert curry(add)(1, 2, 99) == 3


def test_curry_ignores_extra_args_three_arg():
    # three_sum needs 3 args; extra are ignored
    assert curry(three_sum)(1, 2, 3, 999, 1000) == 6


def test_curry_one_at_a_time_after_truncation():
    result = curry(add)(5)(3)
    assert result == 8


# ===========================================================================
# curry — zero-arity functions
# ===========================================================================

def test_curry_zero_arity_calls_immediately():
    def get_42():
        return 42

    result = curry(get_42)
    assert result == 42


def test_curry_zero_arity_with_side_effect():
    calls = []

    def side_effect():
        calls.append(True)
        return "done"

    result = curry(side_effect)
    assert calls == [True]
    assert result == "done"


# ===========================================================================
# curry — unary functions returned as-is
# ===========================================================================

def test_curry_unary_returned_as_is():
    def inc(x):
        return x + 1

    curried = curry(inc)
    # Spec says: returns fn as-is for arity==1
    assert curried is inc


def test_curry_unary_still_works():
    def double(x):
        return x * 2

    curried = curry(double)
    assert curried(5) == 10


# ===========================================================================
# curry — does not mutate original function
# ===========================================================================

def test_curry_does_not_mutate_original():
    original = add

    curry(add)

    # Original still callable with normal signature
    assert original(2, 3) == 5


def test_curry_original_unchanged_after_multiple_calls():
    curry(add)(1)
    curry(add)(2)

    assert add(10, 20) == 30


# ===========================================================================
# curry — composability
# ===========================================================================

def test_curry_enables_point_free_map():
    """curry(add)(1) can be used directly in map."""
    add1 = curry(add)(1)
    assert list(map(add1, [1, 2, 3, 4, 5])) == [2, 3, 4, 5, 6]


def test_curry_enables_point_free_filter():
    def equals(a, b):
        return a == b

    is_zero = curry(equals)(0)
    data = [0, 1, 0, 2, 0, 3]
    assert list(filter(is_zero, data)) == [0, 0, 0]


def test_curry_with_compose_pipeline():
    """Curried functions compose naturally."""
    add1 = curry(add)(1)
    times2 = curry(multiply)(2)

    # Manual compose (f then g): compose(times2, add1)(5) = add1(times2(5)) = 11
    import functools

    def compose(f, g):
        return lambda x: g(f(x))

    pipeline = compose(times2, add1)
    assert pipeline(5) == 11
    assert pipeline(3) == 7


def test_curry_with_reduce():
    """Curry + functools.reduce for accumulation."""
    import functools

    curried_add = curry(add)
    result = functools.reduce(curried_add, [1, 2, 3, 4, 5])
    assert result == 15


# ===========================================================================
# curry — preserves result types
# ===========================================================================

def test_curry_preserves_list_result():
    def fn(a, b):
        return [a, b]

    assert curry(fn)(1)(2) == [1, 2]


def test_curry_preserves_dict_result():
    def fn(a, b):
        return {"sum": a + b}

    assert curry(fn)(3)(4) == {"sum": 7}


def test_curry_preserves_none_result():
    def fn(a, b):
        return None

    assert curry(fn)(1)(2) is None


def test_curry_with_none_as_arg():
    def fn(a, b):
        return (a, b)

    assert curry(fn)(None)(42) == (None, 42)
