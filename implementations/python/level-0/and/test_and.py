"""Tests for the `and` Level-0 primitive."""

import importlib.util
import os

import pytest

# `and` is a Python keyword and `level-0` contains a hyphen, so standard
# import syntax won't work. Load the module directly from its file path.
_spec = importlib.util.spec_from_file_location(
    "and_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

and_ = _mod.and_
and_fn = _mod.and_fn
and_all = _mod.and_all


# ---------------------------------------------------------------------------
# and_ — direct conjunction
# ---------------------------------------------------------------------------

def test_and_both_true():
    assert and_(True, True) is True


def test_and_first_false():
    assert and_(False, True) is False


def test_and_second_false():
    assert and_(True, False) is False


def test_and_both_false():
    assert and_(False, False) is False


def test_and_short_circuit_callable():
    """When first arg is False, a callable second arg must NOT be invoked."""
    called = []

    def side_effect() -> bool:
        called.append(True)
        return True

    and_(False, side_effect)
    assert called == [], "side_effect should not have been called"


def test_and_callable_invoked_when_first_true():
    """When first arg is True, a callable second arg IS invoked."""
    called = []

    def side_effect() -> bool:
        called.append(True)
        return True

    result = and_(True, side_effect)
    assert result is True
    assert called == [True]


def test_and_callable_returns_false():
    assert and_(True, lambda: False) is False


# ---------------------------------------------------------------------------
# and_fn — predicate combiner
# ---------------------------------------------------------------------------

def test_and_fn_both_true():
    pred = and_fn(lambda x: x > 0, lambda x: x < 10)
    assert pred(5) is True


def test_and_fn_second_fails():
    pred = and_fn(lambda x: x > 0, lambda x: x < 10)
    assert pred(15) is False


def test_and_fn_first_fails():
    pred = and_fn(lambda x: x > 0, lambda x: x < 10)
    assert pred(-1) is False


def test_and_fn_returns_callable():
    pred = and_fn(lambda x: x > 0, lambda x: x < 10)
    assert callable(pred)


def test_and_fn_composable():
    """Result of and_fn can itself be used as a predicate in and_fn."""
    in_range = and_fn(lambda x: x > 0, lambda x: x < 100)
    is_even = lambda x: x % 2 == 0
    combined = and_fn(in_range, is_even)
    assert combined(42) is True
    assert combined(43) is False
    assert combined(200) is False


def test_and_fn_string_predicate():
    is_non_empty = lambda s: len(s) > 0
    starts_with_a = lambda s: s.startswith("a")
    pred = and_fn(is_non_empty, starts_with_a)
    assert pred("apple") is True
    assert pred("banana") is False
    assert pred("") is False


# ---------------------------------------------------------------------------
# and_all — N-ary predicate combiner
# ---------------------------------------------------------------------------

def test_and_all_all_true():
    pred = and_all(lambda x: x > 0, lambda x: x < 100, lambda x: x % 2 == 0)
    assert pred(42) is True


def test_and_all_one_false():
    pred = and_all(lambda x: x > 0, lambda x: x < 10, lambda x: x % 2 == 0)
    assert pred(42) is False


def test_and_all_empty_vacuous_truth():
    pred = and_all()
    assert pred(999) is True
    assert pred(0) is True
    assert pred("anything") is True


def test_and_all_short_circuits():
    """After first False predicate, remaining predicates must NOT be called."""
    called = []

    def spy_pred(x: int) -> bool:
        called.append(x)
        return True

    pred = and_all(lambda x: False, spy_pred)
    pred(5)
    assert called == [], "spy_pred should not have been called"


def test_and_all_single_predicate_true():
    pred = and_all(lambda x: x > 0)
    assert pred(1) is True


def test_and_all_single_predicate_false():
    pred = and_all(lambda x: x > 0)
    assert pred(-1) is False


def test_and_all_returns_callable():
    pred = and_all(lambda x: True)
    assert callable(pred)


def test_and_all_guard_conditions():
    """Mirrors the use-case from the spec: guard conditions."""
    is_not_none = lambda x: x is not None
    is_positive = lambda x: x > 0
    is_even = lambda x: x % 2 == 0

    guard = and_all(is_not_none, is_positive, is_even)

    assert guard(4) is True
    assert guard(3) is False    # odd
    assert guard(-2) is False   # negative
    assert guard(None) is False  # None
