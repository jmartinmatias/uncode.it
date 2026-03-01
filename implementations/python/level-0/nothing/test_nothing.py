"""
nothing — pytest test suite

Tests derived from SPEC.md. Covers:
  nothing       — singleton absence value (None)
  is_nothing    — distinguishes nothing from all real values
  with_default  — returns fallback only when value is nothing
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "nothing_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

nothing = _mod.nothing
is_nothing = _mod.is_nothing
with_default = _mod.with_default


# ===========================================================================
# nothing — the singleton
# ===========================================================================

def test_nothing_is_none():
    assert nothing is None


def test_nothing_equals_nothing():
    assert nothing == nothing  # equals(nothing, nothing) → true


# ===========================================================================
# is_nothing — identity check
# ===========================================================================

def test_is_nothing_returns_true_for_nothing():
    assert is_nothing(nothing) is True


def test_is_nothing_returns_true_for_none_directly():
    assert is_nothing(None) is True


@pytest.mark.parametrize("value", [
    0,           # zero is a value, not nothing
    "",          # empty string is a value, not nothing
    False,       # false is a value, not nothing
    [],          # empty list is a value
    {},          # empty dict is a value
    0.0,         # zero float is a value
    "nothing",   # the word "nothing" is a string value
])
def test_is_nothing_returns_false_for_real_values(value):
    assert is_nothing(value) is False


@pytest.mark.parametrize("value", [
    42,
    "hello",
    True,
    [1, 2, 3],
    {"key": "val"},
    3.14,
])
def test_is_nothing_returns_false_for_truthy_values(value):
    assert is_nothing(value) is False


# ===========================================================================
# with_default — fallback when value is nothing
# ===========================================================================

def test_with_default_returns_fallback_when_nothing():
    assert with_default(nothing, 42) == 42


def test_with_default_returns_fallback_for_none():
    assert with_default(None, 42) == 42


def test_with_default_returns_value_when_not_nothing():
    assert with_default(5, 42) == 5


@pytest.mark.parametrize("value,fallback,expected", [
    (nothing, 42,      42),    # nothing → use fallback
    (5,       42,      5),     # real value → keep it
    (0,       99,      0),     # zero is a real value
    ("",      "hi",   ""),     # empty string is a real value
    (False,   True,   False),  # False is a real value
    ("hello", "bye",  "hello"),
])
def test_with_default_parametrized(value, fallback, expected):
    assert with_default(value, fallback) == expected


def test_with_default_fallback_can_be_nothing():
    """withDefault(nothing, nothing) → nothing (fallback is nothing itself)."""
    assert with_default(nothing, nothing) is nothing


def test_with_default_preserves_type_when_value_present():
    assert with_default([1, 2], [3, 4]) == [1, 2]


# ===========================================================================
# Spec edge cases
# ===========================================================================

def test_pair_with_nothing_is_valid():
    """pair(nothing, nothing) is a valid pair — nothing is a usable value."""
    pair = (nothing, nothing)
    assert pair == (None, None)


def test_pair_terminates_linked_list():
    """pair(3, nothing) represents the end of a linked list."""
    node = (3, nothing)
    assert node[0] == 3
    assert is_nothing(node[1])
