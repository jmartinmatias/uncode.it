"""
identity — pytest test suite

Tests derived from SPEC.md. Covers:
  identity          — returns input unchanged for all types
  identity(identity) — self-application
  composition laws  — compose(identity, f) ≡ f, compose(f, identity) ≡ f
  placeholder use   — works as a no-op function argument
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "identity_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

identity = _mod.identity


# ===========================================================================
# Returns input unchanged
# ===========================================================================

def test_identity_integer():
    assert identity(42) == 42


def test_identity_zero():
    assert identity(0) == 0


def test_identity_negative():
    assert identity(-7) == -7


def test_identity_float():
    assert identity(3.14) == pytest.approx(3.14)


def test_identity_string():
    assert identity("hello") == "hello"


def test_identity_empty_string():
    assert identity("") == ""


def test_identity_none():
    assert identity(None) is None


def test_identity_true():
    assert identity(True) is True


def test_identity_false():
    assert identity(False) is False


def test_identity_list():
    lst = [1, 2, 3]
    assert identity(lst) is lst


def test_identity_dict():
    d = {"a": 1}
    assert identity(d) is d


def test_identity_tuple():
    t = (1, 2, 3)
    assert identity(t) is t


def test_identity_set():
    s = {1, 2, 3}
    assert identity(s) is s


def test_identity_bytes():
    b = b"data"
    assert identity(b) is b


# ===========================================================================
# identity(identity) returns identity
# ===========================================================================

def test_identity_of_identity():
    assert identity(identity) is identity


def test_identity_of_lambda():
    fn = lambda x: x * 2
    assert identity(fn) is fn


def test_identity_of_callable():
    def my_func(x):
        return x

    assert identity(my_func) is my_func


# ===========================================================================
# Composition laws
# ===========================================================================

def test_left_identity_with_double():
    def double(x):
        return x * 2

    composed = lambda x: double(identity(x))  # compose(identity, double)
    for v in [1, 5, -3, 0]:
        assert composed(v) == double(v)


def test_right_identity_with_double():
    def double(x):
        return x * 2

    composed = lambda x: identity(double(x))  # compose(double, identity)
    for v in [1, 5, -3, 0]:
        assert composed(v) == double(v)


def test_identity_in_pipeline():
    steps = [lambda x: x + 1, identity, lambda x: x * 3]
    result = 5
    for step in steps:
        result = step(result)
    assert result == 18  # (5 + 1) * 3


# ===========================================================================
# Use as placeholder (empty-pipe default)
# ===========================================================================

def test_identity_as_map_noop():
    data = [1, 2, 3, 4]
    assert list(map(identity, data)) == data


def test_identity_as_filter_passes_truthy():
    data = [0, 1, "", "hi", None, 42]
    assert list(filter(identity, data)) == [1, "hi", 42]


def test_identity_returns_callable():
    assert callable(identity)


def test_identity_with_complex_object():
    class Obj:
        pass

    obj = Obj()
    assert identity(obj) is obj
