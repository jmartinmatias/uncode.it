"""
noop — pytest test suite

Tests derived from SPEC.md. Covers:
  noop — accepts any args, returns None, no side effects
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "noop_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

noop = _mod.noop


# ===========================================================================
# noop — return value is always None
# ===========================================================================

def test_noop_returns_none_no_args():
    assert noop() is None


def test_noop_returns_none_one_arg():
    assert noop(42) is None


def test_noop_returns_none_multiple_args():
    assert noop(1, 2, 3) is None


def test_noop_returns_none_string_arg():
    assert noop("hello") is None


def test_noop_returns_none_mixed_args():
    assert noop(1, "two", None, [3], {"four": 4}) is None


def test_noop_returns_none_kwargs():
    assert noop(x=1, y=2) is None


def test_noop_returns_none_args_and_kwargs():
    assert noop(1, 2, key="value") is None


# ===========================================================================
# noop — callable as a function reference
# ===========================================================================

def test_noop_is_callable():
    assert callable(noop)


def test_noop_usable_as_callback():
    results = []
    for item in [1, 2, 3]:
        result = noop(item)
        results.append(result)
    assert results == [None, None, None]


def test_noop_as_default_callback():
    def run(callback=noop):
        return callback("event")

    assert run() is None
    assert run(noop) is None


# ===========================================================================
# noop — no side effects (state unchanged)
# ===========================================================================

def test_noop_does_not_mutate_list():
    lst = [1, 2, 3]
    noop(lst)
    assert lst == [1, 2, 3]


def test_noop_does_not_mutate_dict():
    d = {"a": 1}
    noop(d)
    assert d == {"a": 1}


def test_noop_repeated_calls_return_none():
    for _ in range(10):
        assert noop() is None
