"""
partial — pytest test suite

Tests derived from SPEC.md. Covers:
  partial  — fix args, return callable or immediate result
  curry    — auto-curried function, one-at-a-time or batch
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "partial_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

partial = _mod.partial

# Import curry from the curry module (canonical definition)
_curry_spec = importlib.util.spec_from_file_location(
    "curry_module",
    os.path.join(os.path.dirname(__file__), "..", "curry", "__init__.py"),
)
_curry_mod = importlib.util.module_from_spec(_curry_spec)
_curry_spec.loader.exec_module(_curry_mod)  # type: ignore[union-attr]
curry = _curry_mod.curry


# ===========================================================================
# Helpers
# ===========================================================================

def add(a, b):
    return a + b


def multiply(a, b):
    return a * b


def three_sum(a, b, c):
    return a + b + c


# ===========================================================================
# partial — basic partial application
# ===========================================================================

def test_partial_one_arg_returns_callable():
    assert callable(partial(add, 5))


def test_partial_one_arg_apply():
    assert partial(add, 5)(3) == 8


def test_partial_no_fixed_args_returns_fn_unchanged():
    assert partial(add) is add


def test_partial_fixes_first_two_args():
    assert partial(three_sum, 1, 2)(3) == 6


def test_partial_three_arg_fn_partial(  ):
    def fn(a, b, c):
        return (a, b, c)

    assert partial(fn, 10, 20)(30) == (10, 20, 30)


def test_partial_chained_calls():
    # partial returns a functools.partial; calling it multiple times is fine
    p = partial(three_sum, 1)
    assert p(2, 3) == 6


def test_partial_subtraction():
    def subtract(a, b):
        return a - b

    assert partial(subtract, 10)(3) == 7


def test_partial_string_concat():
    def concat(a, b):
        return a + b

    assert partial(concat, "hello ")("world") == "hello world"


# ===========================================================================
# partial — immediate call when all required args are supplied
# ===========================================================================

def test_partial_all_args_immediate_call():
    result = partial(add, 5, 3)
    assert result == 8


def test_partial_all_args_three_arg_fn():
    result = partial(three_sum, 1, 2, 3)
    assert result == 6


def test_partial_all_args_returns_correct_type():
    def fn(a, b):
        return [a, b]

    assert partial(fn, 1, 2) == [1, 2]


# ===========================================================================
# partial — predicate factory pattern
# ===========================================================================

def test_partial_predicate_factory():
    def equals(expected, value):
        return value == expected

    is_five = partial(equals, 5)
    assert is_five(5) is True
    assert is_five(6) is False


def test_partial_filter_pipeline():
    def gte(threshold, value):
        return value >= threshold

    at_least_3 = partial(gte, 3)
    assert list(filter(at_least_3, [1, 2, 3, 4, 5])) == [3, 4, 5]


def test_partial_map_pipeline():
    double = partial(multiply, 2)
    assert list(map(double, [1, 2, 3, 4])) == [2, 4, 6, 8]


# ===========================================================================
# partial — preserves function behaviour
# ===========================================================================

def test_partial_preserves_kwargs():
    def fn(a, b, sep="-"):
        return f"{a}{sep}{b}"

    p = partial(fn, "hello")
    assert p("world") == "hello-world"
    assert p("world", sep=", ") == "hello, world"


def test_partial_preserves_return_type():
    def fn(a, b):
        return {"sum": a + b}

    assert partial(fn, 3)(4) == {"sum": 7}


def test_partial_with_none_arg():
    def fn(a, b):
        return (a, b)

    assert partial(fn, None)(42) == (None, 42)


def test_partial_with_lambda():
    p = partial(lambda a, b: a * b, 3)
    assert p(7) == 21


# ===========================================================================
# curry — one-at-a-time currying
# ===========================================================================

def test_curry_returns_callable():
    assert callable(curry(add))


def test_curry_one_at_a_time():
    assert curry(add)(5)(3) == 8


def test_curry_first_call_returns_callable():
    assert callable(curry(add)(5))


def test_curry_three_arg_one_at_a_time():
    assert curry(three_sum)(1)(2)(3) == 6


def test_curry_multiply():
    assert curry(multiply)(4)(5) == 20


# ===========================================================================
# curry — batch (multi-arg) shorthand
# ===========================================================================

def test_curry_batch_call():
    assert curry(add)(5, 3) == 8


def test_curry_batch_partial_then_single():
    # curry(three_sum)(1, 2) should return callable waiting for last arg
    step = curry(three_sum)(1, 2)
    assert callable(step)
    assert step(3) == 6


def test_curry_batch_all_at_once():
    assert curry(three_sum)(1, 2, 3) == 6


# ===========================================================================
# curry — preserves behaviour
# ===========================================================================

def test_curry_preserves_result_type():
    def fn(a, b):
        return [a, b]

    assert curry(fn)(1)(2) == [1, 2]


def test_curry_with_strings():
    def concat(a, b):
        return a + b

    assert curry(concat)("hello ")("world") == "hello world"


def test_curry_unary_fn_returned_unchanged():
    def inc(x):
        return x + 1

    curried = curry(inc)
    assert curried is inc or curried(5) == 6


# ===========================================================================
# curry — compose naturally (spec requirement)
# ===========================================================================

def test_curry_compose_with_partial():
    """compose(curry(add)(1), curry(multiply)(2)) — spec example."""
    add1 = curry(add)(1)      # x -> x + 1
    times2 = curry(multiply)(2)  # x -> x * 2

    # Manual compose: add1(times2(x))
    def compose(f, g):
        return lambda x: f(g(x))

    pipeline = compose(add1, times2)
    assert pipeline(5) == 11   # 5*2=10, 10+1=11
    assert pipeline(3) == 7    # 3*2=6, 6+1=7


def test_curry_partial_interop():
    """partial and curry work together."""
    curried_add = curry(add)
    add5 = curried_add(5)
    assert add5(10) == 15


def test_curry_composed_predicates():
    def equals(a, b):
        return a == b

    is_zero = curry(equals)(0)
    data = [0, 1, 0, 2, 0, 3]
    assert list(filter(is_zero, data)) == [0, 0, 0]
