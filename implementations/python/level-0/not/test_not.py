"""Tests for the `not` Level-0 primitive."""

import importlib.util
import os

import pytest

# `not` is a Python keyword and `level-0` contains a hyphen, so standard
# import syntax won't work. Load the module directly from its file path.
_spec = importlib.util.spec_from_file_location(
    "not_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

not_ = _mod.not_
not_fn = _mod.not_fn


# ---------------------------------------------------------------------------
# not_ — direct negation
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value, expected", [
    (True,  False),
    (False, True),
])
def test_should_negate_boolean(value, expected):
    assert not_(value) is expected


def test_should_return_false_for_true():
    assert not_(True) is False


def test_should_return_true_for_false():
    assert not_(False) is True


# ---------------------------------------------------------------------------
# not_fn — predicate inverter
# ---------------------------------------------------------------------------

def test_should_return_callable():
    pred = not_fn(lambda x: x > 0)
    assert callable(pred)


def test_should_invert_true_predicate():
    is_positive = lambda x: x > 0
    is_not_positive = not_fn(is_positive)
    assert is_not_positive(-1) is True


def test_should_invert_false_predicate():
    is_positive = lambda x: x > 0
    is_not_positive = not_fn(is_positive)
    assert is_not_positive(5) is False


def test_should_preserve_input_signature():
    """not_fn(pred)(x) should pass x through to pred unchanged."""
    received = []
    pred = lambda x: (received.append(x), True)[1]
    not_fn(pred)("hello")
    assert received == ["hello"]


def test_should_support_double_negation_elimination():
    is_even = lambda x: x % 2 == 0
    double_negated = not_fn(not_fn(is_even))
    assert double_negated(4) is True
    assert double_negated(3) is False


def test_should_work_with_string_predicates():
    is_empty = lambda s: len(s) == 0
    is_not_empty = not_fn(is_empty)
    assert is_not_empty("hello") is True
    assert is_not_empty("") is False


def test_should_be_composable_with_filter():
    is_even = lambda x: x % 2 == 0
    is_odd = not_fn(is_even)
    odds = list(filter(is_odd, range(10)))
    assert odds == [1, 3, 5, 7, 9]


def test_should_be_reusable_across_multiple_calls():
    is_positive = lambda x: x > 0
    is_not_positive = not_fn(is_positive)
    assert is_not_positive(-1) is True
    assert is_not_positive(0) is True
    assert is_not_positive(1) is False
