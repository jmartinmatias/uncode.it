"""
compose — pytest test suite

Tests derived from SPEC.md. Covers:
  compose       — binary left-to-right composition
  compose_right — binary right-to-left composition
  compose_all   — N-ary left-to-right composition
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "compose_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

compose = _mod.compose
compose_right = _mod.compose_right
compose_all = _mod.compose_all


# ===========================================================================
# Helpers
# ===========================================================================

def double(x):
    return x * 2


def add1(x):
    return x + 1


def square(x):
    return x ** 2


def to_str(x):
    return str(x)


def identity(x):
    return x


# ===========================================================================
# compose — basic binary left-to-right
# ===========================================================================

def test_compose_returns_callable():
    assert callable(compose(double, add1))


def test_compose_applies_f_then_g():
    # compose(double, add1)(5) → add1(double(5)) → add1(10) → 11
    assert compose(double, add1)(5) == 11


def test_compose_order_matters():
    # compose(add1, double)(5) → double(add1(5)) → double(6) → 12
    assert compose(add1, double)(5) == 12


@pytest.mark.parametrize("x,expected", [
    (0, 1),   # double(0)=0, add1(0)=1
    (1, 3),   # double(1)=2, add1(2)=3
    (5, 11),  # double(5)=10, add1(10)=11
    (-3, -5), # double(-3)=-6, add1(-6)=-5
])
def test_compose_parametrized(x, expected):
    fn = compose(double, add1)
    assert fn(x) == expected


def test_compose_type_transformation():
    # compose number→number→str
    fn = compose(double, to_str)
    assert fn(5) == "10"
    assert isinstance(fn(5), str)


def test_compose_is_lazy():
    """compose should return a function, not execute immediately."""
    calls = []

    def tracked_double(x):
        calls.append(x)
        return x * 2

    fn = compose(tracked_double, add1)
    assert calls == []   # no execution yet
    fn(5)
    assert calls == [5]  # executed on call


# ===========================================================================
# compose — identity laws
# ===========================================================================

def test_compose_left_identity():
    """compose(identity, f) ≡ f"""
    fn = compose(identity, double)
    for x in [0, 1, 5, -3, 100]:
        assert fn(x) == double(x)


def test_compose_right_identity():
    """compose(f, identity) ≡ f"""
    fn = compose(double, identity)
    for x in [0, 1, 5, -3, 100]:
        assert fn(x) == double(x)


# ===========================================================================
# compose — associativity
# ===========================================================================

def test_compose_associativity():
    """compose(compose(f, g), h) ≡ compose(f, compose(g, h))"""
    lhs = compose(compose(double, add1), square)
    rhs = compose(double, compose(add1, square))
    for x in [1, 2, 3, 5, -2]:
        assert lhs(x) == rhs(x)


# ===========================================================================
# compose_right — binary right-to-left
# ===========================================================================

def test_compose_right_returns_callable():
    assert callable(compose_right(add1, double))


def test_compose_right_applies_g_then_f():
    # compose_right(add1, double)(5) → add1(double(5)) → add1(10) → 11
    assert compose_right(add1, double)(5) == 11


def test_compose_right_order_is_mathematical():
    # compose_right(double, add1)(5) → double(add1(5)) → double(6) → 12
    assert compose_right(double, add1)(5) == 12


def test_compose_right_is_inverse_of_compose():
    """compose(f, g) should equal compose_right(g, f) for all x."""
    for x in [1, 2, 3, 5, 10]:
        assert compose(double, add1)(x) == compose_right(add1, double)(x)


@pytest.mark.parametrize("x,expected", [
    (0, 1),   # double(0)=0, add1(0)=1
    (3, 7),   # double(3)=6, add1(6)=7
    (10, 21), # double(10)=20, add1(20)=21
])
def test_compose_right_parametrized(x, expected):
    fn = compose_right(add1, double)
    assert fn(x) == expected


def test_compose_right_is_lazy():
    calls = []

    def tracked_add1(x):
        calls.append(x)
        return x + 1

    fn = compose_right(tracked_add1, double)
    assert calls == []
    fn(5)
    assert calls == [10]  # double ran first → 10, then add1 ran with 10


# ===========================================================================
# compose_all — N-ary left-to-right
# ===========================================================================

def test_compose_all_no_args_is_identity():
    fn = compose_all()
    assert fn(42) == 42
    assert fn("hello") == "hello"
    assert fn([1, 2, 3]) == [1, 2, 3]


def test_compose_all_single_fn_is_fn():
    fn = compose_all(double)
    assert fn(5) == double(5)


def test_compose_all_two_fns():
    fn = compose_all(double, add1)
    assert fn(5) == 11


def test_compose_all_three_fns():
    # add1(3)=4, double(4)=8, square(8)=64
    fn = compose_all(add1, double, square)
    assert fn(3) == 64


def test_compose_all_four_fns():
    # add1(1)=2, double(2)=4, add1(4)=5, double(5)=10
    fn = compose_all(add1, double, add1, double)
    assert fn(1) == 10


@pytest.mark.parametrize("x,expected", [
    (1, 10),  # add1→2, double→4, add1→5, double→10
    (2, 14),  # add1→3, double→6, add1→7, double→14
    (0, 6),   # add1→1, double→2, add1→3, double→6
])
def test_compose_all_parametrized(x, expected):
    # add1→double→add1→double
    fn = compose_all(add1, double, add1, double)
    assert fn(x) == expected


def test_compose_all_returns_callable():
    assert callable(compose_all(double, add1))
    assert callable(compose_all())


def test_compose_all_is_lazy():
    calls = []

    def tracked(x):
        calls.append(x)
        return x

    fn = compose_all(tracked, tracked)
    assert calls == []
    fn(7)
    assert len(calls) == 2


def test_compose_all_type_pipeline():
    # number → doubled → str → uppercased prefix
    fn = compose_all(double, to_str, lambda s: f"result:{s}")
    assert fn(5) == "result:10"


# ===========================================================================
# compose_all — consistency with compose
# ===========================================================================

def test_compose_all_two_args_matches_compose():
    for x in [0, 1, 5, -3]:
        assert compose_all(double, add1)(x) == compose(double, add1)(x)


def test_compose_all_three_args_consistent():
    manual = compose(compose(double, add1), square)
    pipeline = compose_all(double, add1, square)
    for x in [1, 2, 3, 5]:
        assert pipeline(x) == manual(x)
