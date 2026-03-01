"""
apply — pytest test suite

Tests derived from SPEC.md. Covers:
  apply        — basic function application
  apply_to     — flipped application (value first)
  apply_all    — spread application with multiple arguments
  apply_later  — deferred application (thunk creation)
  edge cases   — identity, constants, errors
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "apply_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

apply = _mod.apply
apply_to = _mod.apply_to
apply_all = _mod.apply_all
apply_later = _mod.apply_later


# ===========================================================================
# apply(fn, value) — basic function application
# ===========================================================================

def test_apply_simple_function():
    """Test basic function application."""
    assert apply(str.upper, "hello") == "HELLO"
    assert apply(lambda x: x * 2, 5) == 10
    assert apply(abs, -42) == 42


def test_apply_with_identity():
    """Test apply with identity function."""
    identity = lambda x: x
    assert apply(identity, 42) == 42
    assert apply(identity, "test") == "test"
    assert apply(identity, None) is None


def test_apply_with_constant():
    """Test apply with constant function."""
    constant = lambda _: "always this"
    assert apply(constant, 1) == "always this"
    assert apply(constant, None) == "always this"


def test_apply_different_types():
    """Test apply with different value types."""
    assert apply(len, "hello") == 5
    assert apply(len, [1, 2, 3, 4]) == 4
    assert apply(bool, 0) is False
    assert apply(bool, 42) is True


def test_apply_with_none():
    """Test apply with None values."""
    fn = lambda x: x is None
    assert apply(fn, None) is True
    assert apply(fn, 42) is False


# ===========================================================================
# apply_to(value) — flipped application
# ===========================================================================

def test_apply_to_basic():
    """Test basic apply_to usage."""
    applier = apply_to(5)
    assert applier(str) == "5"
    assert applier(lambda x: x * 2) == 10
    assert applier(lambda x: x + 1) == 6


def test_apply_to_with_string():
    """Test apply_to with string value."""
    applier = apply_to("hello")
    assert applier(str.upper) == "HELLO"
    assert applier(len) == 5
    assert applier(lambda s: s[:2]) == "he"


def test_apply_to_point_free_style():
    """Test apply_to enabling point-free style."""
    # Applying multiple functions to one value
    value = 10
    applier = apply_to(value)
    functions = [str, lambda x: x * 2, lambda x: x / 2]
    results = [applier(fn) for fn in functions]
    assert results == ["10", 20, 5.0]


def test_apply_to_with_none():
    """Test apply_to with None value."""
    applier = apply_to(None)
    assert applier(lambda x: x is None) is True
    assert applier(str) == "None"


# ===========================================================================
# apply_all(fn, values) — spread application
# ===========================================================================

def test_apply_all_simple():
    """Test basic apply_all usage."""
    assert apply_all(max, [1, 5, 3]) == 5
    assert apply_all(min, [1, 5, 3]) == 1
    assert apply_all(lambda a, b: a + b, [3, 7]) == 10


def test_apply_all_three_args():
    """Test apply_all with three arguments."""
    def add_three(a, b, c):
        return a + b + c
    
    assert apply_all(add_three, [1, 2, 3]) == 6
    assert apply_all(add_three, [10, 20, 30]) == 60


def test_apply_all_single_arg():
    """Test apply_all with single argument."""
    assert apply_all(abs, [-42]) == 42
    assert apply_all(str.upper, ["hello"]) == "HELLO"


def test_apply_all_no_args():
    """Test apply_all with no arguments."""
    def no_args():
        return "called"
    
    assert apply_all(no_args, []) == "called"


@pytest.mark.parametrize("values,expected", [
    ([1, 2], 3),
    ([10, 5], 15),
    ([-3, 7], 4),
    ([0, 0], 0),
])
def test_apply_all_parametrized(values, expected):
    """Test apply_all with various value pairs."""
    assert apply_all(lambda a, b: a + b, values) == expected


# ===========================================================================
# apply_later(fn, value) — deferred application
# ===========================================================================

def test_apply_later_basic():
    """Test basic apply_later usage."""
    thunk = apply_later(str.upper, "hello")
    assert callable(thunk)
    assert thunk() == "HELLO"


def test_apply_later_deferred_execution():
    """Test that apply_later truly defers execution."""
    side_effect = []
    
    def fn_with_side_effect(x):
        side_effect.append(x)
        return x * 2
    
    # Creating the thunk should not execute the function
    thunk = apply_later(fn_with_side_effect, 5)
    assert side_effect == []
    
    # Calling the thunk should execute it
    result = thunk()
    assert result == 10
    assert side_effect == [5]


def test_apply_later_multiple_calls():
    """Test that thunk can be called multiple times."""
    thunk = apply_later(lambda x: x + 1, 5)
    assert thunk() == 6
    assert thunk() == 6  # Same result on second call


def test_apply_later_with_error():
    """Test that apply_later defers errors until thunk is called."""
    # This should not raise an error when creating the thunk
    thunk = apply_later(lambda x: x / 0, 1)
    assert callable(thunk)
    
    # But should raise when the thunk is called
    with pytest.raises(ZeroDivisionError):
        thunk()


def test_apply_later_with_none():
    """Test apply_later with None values."""
    thunk = apply_later(lambda x: x is None, None)
    assert thunk() is True


# ===========================================================================
# Edge cases and composition laws
# ===========================================================================

def test_apply_identity_law():
    """Test that apply with identity preserves the value."""
    identity = lambda x: x
    values = [42, "test", None, [], {}]
    for value in values:
        assert apply(identity, value) is value


def test_apply_constant_law():
    """Test that apply with constant ignores the input."""
    const_42 = lambda _: 42
    values = [1, "test", None, []]
    for value in values:
        assert apply(const_42, value) == 42


def test_apply_to_equivalence():
    """Test that apply_to(x)(fn) == apply(fn, x)."""
    fn = lambda x: x * 2
    value = 5
    assert apply_to(value)(fn) == apply(fn, value)


def test_apply_all_single_value_equivalence():
    """Test that apply_all(fn, [x]) == apply(fn, x) for single argument."""
    fn = lambda x: x * 2
    value = 5
    assert apply_all(fn, [value]) == apply(fn, value)


def test_composition_with_apply():
    """Test composition using apply."""
    def double(x):
        return x * 2
    
    def add_one(x):
        return x + 1
    
    # Simulating compose(double, add_one)(5)
    # which should be add_one(double(5)) = add_one(10) = 11
    result = apply(add_one, apply(double, 5))
    assert result == 11