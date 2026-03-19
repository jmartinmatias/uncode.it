"""Tests for the `or` Level-0 primitive."""

import importlib.util
import os

import pytest

# `or` is a Python keyword and `level-0` contains a hyphen, so standard
# import syntax won't work. Load the module directly from its file path.
_spec = importlib.util.spec_from_file_location(
    "or_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

or_ = _mod.or_
or_fn = _mod.or_fn
or_all = _mod.or_all


# ---------------------------------------------------------------------------
# or_ — direct disjunction
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("a, b, expected", [
    (True,  True,  True),
    (True,  False, True),
    (False, True,  True),
    (False, False, False),
])
def test_should_return_correct_disjunction(a, b, expected):
    assert or_(a, b) is expected


def test_should_short_circuit_when_first_is_true():
    """When a is True, b should not matter."""
    assert or_(True, False) is True


def test_should_return_false_when_both_false():
    assert or_(False, False) is False


# ---------------------------------------------------------------------------
# or_fn — binary predicate combiner
# ---------------------------------------------------------------------------

def test_or_fn_should_return_callable():
    pred = or_fn(lambda x: x > 0, lambda x: x < -10)
    assert callable(pred)


def test_or_fn_should_return_true_when_first_passes():
    pred = or_fn(lambda x: x > 0, lambda x: x < -10)
    assert pred(5) is True


def test_or_fn_should_return_true_when_second_passes():
    pred = or_fn(lambda x: x > 0, lambda x: x < -10)
    assert pred(-20) is True


def test_or_fn_should_return_false_when_neither_passes():
    pred = or_fn(lambda x: x > 0, lambda x: x < -10)
    assert pred(-5) is False


def test_or_fn_should_short_circuit():
    """If pred1 returns True, pred2 must NOT be called."""
    called = []

    def spy(x: int) -> bool:
        called.append(x)
        return True

    pred = or_fn(lambda x: True, spy)
    pred(5)
    assert called == [], "spy should not have been called after first True"


# ---------------------------------------------------------------------------
# or_all — N-ary predicate combiner
# ---------------------------------------------------------------------------

def test_or_all_should_return_callable():
    pred = or_all(lambda x: x > 0)
    assert callable(pred)


def test_or_all_should_return_true_when_any_passes():
    pred = or_all(
        lambda x: x > 100,
        lambda x: x < -100,
        lambda x: x == 42,
    )
    assert pred(42) is True


def test_or_all_should_return_false_when_none_pass():
    pred = or_all(
        lambda x: x > 100,
        lambda x: x < -100,
    )
    assert pred(50) is False


def test_or_all_empty_predicates_vacuous_false():
    pred = or_all()
    assert pred(0) is False
    assert pred(999) is False
    assert pred("anything") is False


def test_or_all_should_short_circuit_at_first_true():
    """After the first True predicate, remaining predicates must NOT be called."""
    called = []

    def spy(x: int) -> bool:
        called.append(x)
        return False

    pred = or_all(lambda x: True, spy)
    pred(5)
    assert called == [], "spy should not have been called after first True"


def test_or_all_single_predicate_true():
    pred = or_all(lambda x: x > 0)
    assert pred(1) is True


def test_or_all_single_predicate_false():
    pred = or_all(lambda x: x > 0)
    assert pred(-1) is False


def test_or_all_should_be_composable():
    """Result of or_all can itself be used as a predicate."""
    is_big = or_all(lambda x: x > 100, lambda x: x < -100)
    is_special = lambda x: x == 42
    combined = or_all(is_big, is_special)
    assert combined(42) is True
    assert combined(200) is True
    assert combined(50) is False


def test_or_all_should_work_with_string_predicates():
    pred = or_all(
        lambda s: s.startswith("a"),
        lambda s: s.endswith("z"),
    )
    assert pred("apple") is True
    assert pred("fuzz") is True
    assert pred("banana") is False
