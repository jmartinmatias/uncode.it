"""Tests for the `constant` Level-0 primitive."""

import importlib.util
import os

import pytest

_spec = importlib.util.spec_from_file_location(
    "constant_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

constant = _mod.constant


# ---------------------------------------------------------------------------
# Basic behaviour
# ---------------------------------------------------------------------------

def test_should_return_callable():
    assert callable(constant(42))


def test_should_return_value_when_called_with_no_args():
    assert constant(42)() == 42


def test_should_return_value_when_called_with_one_arg():
    assert constant(42)(99) == 42


def test_should_return_value_when_called_with_multiple_args():
    assert constant(42)(1, 2, 3) == 42


def test_should_ignore_keyword_arguments():
    assert constant(42)(x=1, y=2) == 42


def test_should_ignore_mixed_args_and_kwargs():
    assert constant("hello")(1, 2, key="value") == "hello"


# ---------------------------------------------------------------------------
# Identity — exact same reference, not a copy
# ---------------------------------------------------------------------------

def test_should_return_exact_same_reference_for_list():
    original = [1, 2, 3]
    f = constant(original)
    assert f() is original


def test_should_return_exact_same_reference_for_dict():
    original = {"a": 1}
    f = constant(original)
    assert f("anything") is original


def test_should_return_exact_same_reference_on_repeated_calls():
    original = [1, 2, 3]
    f = constant(original)
    assert f() is f() is original


# ---------------------------------------------------------------------------
# Works with any type
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("value", [
    0,
    -1,
    3.14,
    "",
    "hello",
    None,
    True,
    False,
    [],
    {},
    (1, 2),
])
def test_should_work_with_any_type(value):
    f = constant(value)
    assert f() is value


def test_should_wrap_callable():
    fn = lambda x: x * 2
    f = constant(fn)
    assert f(99) is fn


def test_should_wrap_none():
    f = constant(None)
    assert f(1, 2, 3) is None


# ---------------------------------------------------------------------------
# Multiple independent constants do not interfere
# ---------------------------------------------------------------------------

def test_should_not_share_state_between_independent_constants():
    a = constant(1)
    b = constant(2)
    assert a() == 1
    assert b() == 2
    assert a(99) == 1
    assert b(99) == 2


# ---------------------------------------------------------------------------
# Use-case: default / fallback value
# ---------------------------------------------------------------------------

def test_should_serve_as_default_branch_value():
    """Simulates: if_then(pred, transform, constant(fallback))."""
    fallback = constant("default")
    pred = lambda x: x > 0
    result = (lambda x: str(x * 2) if pred(x) else fallback(x))(-5)
    assert result == "default"
