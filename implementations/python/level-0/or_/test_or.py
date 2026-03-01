"""or_ — pytest test suite

Tests derived from SPEC.md. Covers:
  or_     — direct boolean disjunction with short-circuit semantics
  or_fn   — binary predicate combiner with short-circuit
  or_all  — N-ary predicate combiner (any(), vacuously false for zero preds)
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (directory name contains underscore)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "or_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

or_ = _mod.or_
or_fn = _mod.or_fn
or_all = _mod.or_all


# ===========================================================================
# or_ — direct disjunction
# ===========================================================================

def test_or_true_true():
    assert or_(True, True) is True


def test_or_true_false():
    assert or_(True, False) is True


def test_or_false_true():
    assert or_(False, True) is True


def test_or_false_false():
    assert or_(False, False) is False


def test_or_returns_bool():
    assert type(or_(1, 0)) is bool
    assert type(or_(0, 0)) is bool


def test_or_truthy_values():
    assert or_(1, 0) is True
    assert or_(0, 1) is True
    assert or_("x", "") is True


def test_or_falsy_values():
    assert or_(0, "") is False
    assert or_(None, False) is False


def test_or_short_circuit_truthy_first():
    """If first is truthy, second is not needed — result is True regardless."""
    assert or_(True, False) is True
    assert or_(True, None) is True
    assert or_(1, 0) is True


def test_or_short_circuit_falsy_first():
    """If first is falsy, second determines the result."""
    assert or_(False, True) is True
    assert or_(False, False) is False
    assert or_(0, 1) is True


# ===========================================================================
# or_fn — binary predicate combiner
# ===========================================================================

def test_or_fn_returns_callable():
    is_pos = lambda x: x > 0
    is_even = lambda x: x % 2 == 0
    assert callable(or_fn(is_pos, is_even))


def test_or_fn_both_false():
    is_pos = lambda x: x > 0
    is_even = lambda x: x % 2 == 0
    assert or_fn(is_pos, is_even)(-3) is False  # negative and odd


def test_or_fn_first_true():
    is_pos = lambda x: x > 0
    is_even = lambda x: x % 2 == 0
    assert or_fn(is_pos, is_even)(3) is True  # positive (odd)


def test_or_fn_second_true():
    is_pos = lambda x: x > 0
    is_even = lambda x: x % 2 == 0
    assert or_fn(is_pos, is_even)(-2) is True  # negative but even


def test_or_fn_both_true():
    is_pos = lambda x: x > 0
    is_even = lambda x: x % 2 == 0
    assert or_fn(is_pos, is_even)(4) is True  # positive and even


def test_or_fn_short_circuit_skips_second():
    """pred2 must not be called when pred1 returns True."""
    calls = []

    def pred1(x):
        calls.append("pred1")
        return True

    def pred2(x):
        calls.append("pred2")
        return False

    result = or_fn(pred1, pred2)(42)
    assert result is True
    assert calls == ["pred1"]


def test_or_fn_calls_both_when_first_false():
    calls = []

    def pred1(x):
        calls.append("pred1")
        return False

    def pred2(x):
        calls.append("pred2")
        return True

    result = or_fn(pred1, pred2)(42)
    assert result is True
    assert calls == ["pred1", "pred2"]


def test_or_fn_access_grant_example():
    """orFn(isPremium, isAdmin) — either grants access."""
    is_premium = lambda user: user.get("premium", False)
    is_admin = lambda user: user.get("admin", False)
    has_access = or_fn(is_premium, is_admin)

    assert has_access({"premium": True, "admin": False}) is True
    assert has_access({"premium": False, "admin": True}) is True
    assert has_access({"premium": True, "admin": True}) is True
    assert has_access({"premium": False, "admin": False}) is False


def test_or_fn_returns_bool():
    p = lambda x: x
    assert type(or_fn(p, p)(1)) is bool
    assert type(or_fn(p, p)(0)) is bool


# ===========================================================================
# or_all — N-ary predicate combiner
# ===========================================================================

def test_or_all_returns_callable():
    assert callable(or_all())
    assert callable(or_all(lambda x: x > 0))


def test_or_all_zero_predicates_always_false():
    """Vacuous: no predicates → always False."""
    always_false = or_all()
    assert always_false(True) is False
    assert always_false(42) is False
    assert always_false(None) is False


def test_or_all_single_true():
    assert or_all(lambda x: x > 0)(5) is True


def test_or_all_single_false():
    assert or_all(lambda x: x > 0)(-1) is False


def test_or_all_multiple_all_false():
    is_pos = lambda x: x > 0
    is_even = lambda x: x % 2 == 0
    is_big = lambda x: x > 100
    assert or_all(is_pos, is_even, is_big)(-3) is False  # negative, odd, small


def test_or_all_multiple_one_true():
    is_pos = lambda x: x > 0
    is_even = lambda x: x % 2 == 0
    is_big = lambda x: x > 100
    assert or_all(is_pos, is_even, is_big)(-2) is True  # negative but even


def test_or_all_multiple_all_true():
    is_pos = lambda x: x > 0
    is_even = lambda x: x % 2 == 0
    is_big = lambda x: x > 100
    assert or_all(is_pos, is_even, is_big)(200) is True


def test_or_all_short_circuits():
    """or_all stops at the first True predicate."""
    calls = []

    def p1(x):
        calls.append("p1")
        return True

    def p2(x):
        calls.append("p2")
        return False

    def p3(x):
        calls.append("p3")
        return True

    result = or_all(p1, p2, p3)(0)
    assert result is True
    assert calls == ["p1"]  # p2 and p3 never called


def test_or_all_calls_until_first_true():
    calls = []

    def p1(x):
        calls.append("p1")
        return False

    def p2(x):
        calls.append("p2")
        return False

    def p3(x):
        calls.append("p3")
        return True

    result = or_all(p1, p2, p3)(0)
    assert result is True
    assert calls == ["p1", "p2", "p3"]


def test_or_all_calls_all_when_all_false():
    calls = []

    def p1(x):
        calls.append("p1")
        return False

    def p2(x):
        calls.append("p2")
        return False

    result = or_all(p1, p2)(0)
    assert result is False
    assert calls == ["p1", "p2"]


def test_or_all_equivalent_to_or_fn_for_two_predicates():
    is_pos = lambda x: x > 0
    is_even = lambda x: x % 2 == 0
    for val in [-3, -2, 0, 1, 3, 4]:
        assert or_all(is_pos, is_even)(val) == or_fn(is_pos, is_even)(val)


def test_or_all_returns_bool():
    p = lambda x: x
    assert type(or_all(p)(1)) is bool
    assert type(or_all(p)(0)) is bool


def test_or_all_used_in_filter():
    """or_all as a filter predicate."""
    is_neg = lambda x: x < 0
    is_big = lambda x: x > 100
    data = [-5, 0, 50, 200, -1, 99, 101]
    special = list(filter(or_all(is_neg, is_big), data))
    assert special == [-5, 200, -1, 101]


def test_or_all_five_predicates():
    preds = [lambda x, i=i: x == i for i in range(5)]
    combined = or_all(*preds)
    for val in range(5):
        assert combined(val) is True
    assert combined(99) is False
