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
combine_predicates = _mod.combine_predicates


# ---------------------------------------------------------------------------
# and_ — direct conjunction
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("a, b, expected", [
    (True,  True,  True),
    (True,  False, False),
    (False, True,  False),
    (False, False, False),
])
def test_should_return_correct_conjunction(a, b, expected):
    assert and_(a, b) is expected


def test_should_return_false_when_first_is_false():
    assert and_(False, True) is False


def test_should_return_true_when_both_true():
    assert and_(True, True) is True


def test_should_return_false_when_second_is_false():
    assert and_(True, False) is False


# ---------------------------------------------------------------------------
# combine_predicates — N-ary predicate combiner
# ---------------------------------------------------------------------------

def test_should_return_callable_from_combine_predicates():
    pred = combine_predicates(lambda x: x > 0)
    assert callable(pred)


def test_should_return_true_when_all_predicates_pass():
    pred = combine_predicates(
        lambda x: x > 0,
        lambda x: x < 100,
        lambda x: x % 2 == 0,
    )
    assert pred(42) is True


@pytest.mark.parametrize("value, description", [
    (-1,  "negative — fails first predicate"),
    (200, "too large — fails second predicate"),
    (43,  "odd — fails third predicate"),
])
def test_should_return_false_when_any_predicate_fails(value, description):
    pred = combine_predicates(
        lambda x: x > 0,
        lambda x: x < 100,
        lambda x: x % 2 == 0,
    )
    assert pred(value) is False, description


def test_should_return_true_for_empty_predicates_vacuous_truth():
    pred = combine_predicates()
    assert pred(0) is True
    assert pred(999) is True
    assert pred("anything") is True


def test_should_short_circuit_at_first_failing_predicate():
    """After the first False predicate, remaining predicates must NOT be called."""
    called = []

    def spy(x: int) -> bool:
        called.append(x)
        return True

    pred = combine_predicates(lambda x: False, spy)
    pred(5)
    assert called == [], "spy should not have been called after first False"


def test_should_handle_single_predicate_true():
    pred = combine_predicates(lambda x: x > 0)
    assert pred(1) is True


def test_should_handle_single_predicate_false():
    pred = combine_predicates(lambda x: x > 0)
    assert pred(-1) is False


def test_should_be_composable():
    """Result of combine_predicates can itself be used as a predicate input."""
    in_range = combine_predicates(lambda x: x > 0, lambda x: x < 100)
    is_even = lambda x: x % 2 == 0
    combined = combine_predicates(in_range, is_even)
    assert combined(42) is True
    assert combined(43) is False
    assert combined(200) is False


def test_should_work_with_string_predicates():
    pred = combine_predicates(
        lambda s: len(s) > 0,
        lambda s: s.startswith("a"),
    )
    assert pred("apple") is True
    assert pred("banana") is False
    assert pred("") is False


def test_should_implement_guard_conditions_from_spec():
    """Mirrors the guard condition use-case: andAll(isNotNull, isPositive, isEven)."""
    is_not_none = lambda x: x is not None
    is_positive = lambda x: x > 0
    is_even = lambda x: x % 2 == 0

    guard = combine_predicates(is_not_none, is_positive, is_even)

    assert guard(4) is True
    assert guard(3) is False    # odd
    assert guard(-2) is False   # negative
    assert guard(None) is False  # None
