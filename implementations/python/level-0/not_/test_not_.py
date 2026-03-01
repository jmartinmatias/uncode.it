"""
not_ — pytest test suite

Tests derived from SPEC.md. Covers:
  not_    — direct boolean negation of any value
  not_fn  — predicate inverter: not_fn(pred)(x) ≡ not_(pred(x))
  double  — not_fn(not_fn(pred)) ≡ pred (double negation elimination)
  composability — use with filter, map, higher-order functions
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "not_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

not_ = _mod.not_
not_fn = _mod.not_fn


# ===========================================================================
# not_ — direct negation
# ===========================================================================

def test_not_true():
    assert not_(True) is False


def test_not_false():
    assert not_(False) is True


def test_not_zero():
    assert not_(0) is True


def test_not_nonzero():
    assert not_(1) is False


def test_not_negative():
    assert not_(-1) is False


def test_not_empty_string():
    assert not_("") is True


def test_not_nonempty_string():
    assert not_("hello") is False


def test_not_none():
    assert not_(None) is True


def test_not_empty_list():
    assert not_([]) is True


def test_not_nonempty_list():
    assert not_([1, 2]) is False


def test_not_empty_dict():
    assert not_({}) is True


def test_not_nonempty_dict():
    assert not_({"a": 1}) is False


def test_not_returns_bool():
    assert isinstance(not_(42), bool)
    assert isinstance(not_(0), bool)


# ===========================================================================
# not_fn — predicate inverter
# ===========================================================================

def test_not_fn_inverts_is_even():
    def is_even(n):
        return n % 2 == 0

    is_odd = not_fn(is_even)
    assert is_odd(2) is False
    assert is_odd(3) is True


def test_not_fn_with_str_isdigit():
    is_not_digit = not_fn(str.isdigit)
    assert is_not_digit("5") is False
    assert is_not_digit("x") is True


def test_not_fn_with_none_check():
    def is_none(x):
        return x is None

    is_not_none = not_fn(is_none)
    assert is_not_none(None) is False
    assert is_not_none(0) is True
    assert is_not_none("") is True


def test_not_fn_returns_callable():
    is_odd = not_fn(lambda x: x % 2 == 0)
    assert callable(is_odd)


def test_not_fn_returns_bool():
    is_odd = not_fn(lambda x: x % 2 == 0)
    assert isinstance(is_odd(3), bool)
    assert isinstance(is_odd(4), bool)


def test_not_fn_with_kwargs():
    def starts_with(text, prefix="a"):
        return text.startswith(prefix)

    does_not_start = not_fn(starts_with)
    assert does_not_start("apple") is False
    assert does_not_start("banana") is True
    assert does_not_start("banana", prefix="b") is False


def test_not_fn_preserves_name():
    def is_positive(x):
        return x > 0

    inverted = not_fn(is_positive)
    assert inverted.__name__ == "is_positive"


def test_not_fn_preserves_doc():
    def is_positive(x):
        """Returns True if x is positive."""
        return x > 0

    inverted = not_fn(is_positive)
    assert "positive" in (inverted.__doc__ or "")


# ===========================================================================
# not_fn(pred)(x) ≡ not_(pred(x))
# ===========================================================================

def test_not_fn_equiv_to_not_of_pred():
    def is_even(n):
        return n % 2 == 0

    for v in range(-5, 6):
        assert not_fn(is_even)(v) == not_(is_even(v))


def test_not_fn_equiv_various_predicates():
    predicates = [
        lambda x: x > 0,
        lambda x: x == 0,
        bool,
    ]
    values = [-1, 0, 1, 2, 42]

    for pred in predicates:
        for v in values:
            assert not_fn(pred)(v) == not_(pred(v))


# ===========================================================================
# Double negation elimination: not_fn(not_fn(pred))(x) ≡ pred(x)
# ===========================================================================

def test_double_not_fn_is_transparent():
    def is_even(n):
        return n % 2 == 0

    double_negated = not_fn(not_fn(is_even))
    for v in range(-5, 6):
        assert bool(double_negated(v)) == bool(is_even(v))


def test_double_not_fn_with_str_predicate():
    double_negated = not_fn(not_fn(str.isdigit))
    assert double_negated("5") == str.isdigit("5")
    assert double_negated("x") == str.isdigit("x")


# ===========================================================================
# Composability with filter, map, higher-order functions
# ===========================================================================

def test_not_fn_with_filter():
    data = [1, 2, 3, 4, 5, 6]
    is_even = lambda x: x % 2 == 0
    odds = list(filter(not_fn(is_even), data))
    assert odds == [1, 3, 5]


def test_not_fn_with_filter_none():
    data = [0, 1, None, 2, "", "hi", False, True]
    truthy_only = list(filter(not_fn(lambda x: not x), data))
    assert truthy_only == [1, 2, "hi", True]


def test_not_fn_with_map():
    data = [True, False, True, False]
    result = list(map(not_fn(lambda x: x), data))
    assert result == [False, True, False, True]


def test_not_fn_as_argument():
    """not_fn used as a higher-order argument."""
    def apply_pred(pred, values):
        return [v for v in values if pred(v)]

    is_odd = not_fn(lambda x: x % 2 == 0)
    assert apply_pred(is_odd, [1, 2, 3, 4, 5]) == [1, 3, 5]
