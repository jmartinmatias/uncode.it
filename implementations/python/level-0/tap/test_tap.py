"""
tap — pytest test suite

Tests derived from SPEC.md. Covers:
  basic passthrough     — tap(fn)(x) returns x unchanged
  side-effect execution — fn is called exactly once with x
  return value ignored  — fn's return value is discarded
  error propagation     — exceptions from fn are not swallowed
  identity tap          — tap(identity)(x) == x
  composability         — multiple taps in a pipeline
  type preservation     — works with any value type
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "tap_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

tap = _mod.tap


# ===========================================================================
# Basic passthrough — original value returned unchanged
# ===========================================================================

def test_tap_returns_original_value():
    result = tap(lambda x: None)(42)
    assert result == 42


def test_tap_returns_original_string():
    result = tap(lambda x: x.upper())("hello")
    assert result == "hello"


def test_tap_returns_original_list():
    original = [1, 2, 3]
    result = tap(lambda x: None)(original)
    assert result == [1, 2, 3]


def test_tap_returns_exact_same_object():
    original = {"key": "value"}
    result = tap(lambda x: None)(original)
    assert result is original


def test_tap_returns_none_value():
    result = tap(lambda x: "ignored")(None)
    assert result is None


def test_tap_returns_zero():
    result = tap(lambda x: x + 1)(0)
    assert result == 0


def test_tap_returns_false():
    result = tap(lambda x: not x)(False)
    assert result is False


# ===========================================================================
# Side-effect execution — fn is called with the value
# ===========================================================================

def test_tap_calls_fn_once():
    calls = []
    tap(calls.append)(99)
    assert calls == [99]


def test_tap_fn_receives_correct_value():
    received = []
    tap(received.append)("hello")
    assert received == ["hello"]


def test_tap_fn_called_on_every_invocation():
    log = []
    tapped = tap(log.append)
    tapped(1)
    tapped(2)
    tapped(3)
    assert log == [1, 2, 3]


def test_tap_side_effect_mutates_external_state():
    state = {"count": 0}

    def increment(x):
        state["count"] += 1

    tapped = tap(increment)
    tapped("a")
    tapped("b")
    assert state["count"] == 2


# ===========================================================================
# Return value of fn is ignored
# ===========================================================================

def test_tap_ignores_fn_return_value():
    result = tap(lambda x: x * 1000)(5)
    assert result == 5


def test_tap_ignores_fn_return_none():
    def fn(x):
        return None

    result = tap(fn)(7)
    assert result == 7


def test_tap_ignores_fn_return_string():
    result = tap(lambda x: "mutated")("original")
    assert result == "original"


# ===========================================================================
# Error propagation — exceptions from fn propagate unchanged
# ===========================================================================

def test_tap_propagates_exception():
    def boom(x):
        raise ValueError("side-effect failed")

    with pytest.raises(ValueError, match="side-effect failed"):
        tap(boom)(42)


def test_tap_does_not_swallow_type_error():
    def strict(x):
        if not isinstance(x, int):
            raise TypeError("expected int")

    with pytest.raises(TypeError):
        tap(strict)("not an int")


def test_tap_exception_preserves_value_flow_not_applicable():
    """When fn raises, tap raises — value is NOT returned."""
    raised = False
    try:
        tap(lambda x: (_ for _ in ()).throw(RuntimeError("err")))(10)
    except RuntimeError:
        raised = True
    assert raised


# ===========================================================================
# Identity tap — tap(identity)(x) == x
# ===========================================================================

def test_tap_with_identity_fn():
    identity = lambda x: x
    result = tap(identity)(42)
    assert result == 42


def test_tap_with_identity_no_mutation():
    identity = lambda x: x
    original = [1, 2, 3]
    result = tap(identity)(original)
    assert result is original


# ===========================================================================
# Composability — multiple taps in a pipeline
# ===========================================================================

def test_tap_chained_manually():
    log1 = []
    log2 = []

    value = 10
    value = tap(log1.append)(value)
    value = tap(log2.append)(value)
    value = value * 2

    assert value == 20
    assert log1 == [10]
    assert log2 == [10]


def test_tap_in_reduce_pipeline():
    from functools import reduce

    log = []

    def apply(value, fn):
        return fn(value)

    pipeline = [
        tap(log.append),
        lambda x: x + 1,
        tap(log.append),
        lambda x: x * 2,
    ]

    result = reduce(apply, pipeline, 5)
    assert result == 12          # (5 + 1) * 2
    assert log == [5, 6]         # logged before each transform


def test_tap_does_not_interfere_with_chained_transforms():
    log = []
    tapped = tap(log.append)

    data = [1, 2, 3]
    passed = tapped(data)
    doubled = [x * 2 for x in passed]

    assert doubled == [2, 4, 6]
    assert log == [[1, 2, 3]]


# ===========================================================================
# Type preservation — works with any value type
# ===========================================================================

def test_tap_with_integer():
    assert tap(lambda x: None)(100) == 100


def test_tap_with_float():
    assert tap(lambda x: None)(3.14) == pytest.approx(3.14)


def test_tap_with_tuple():
    t = (1, 2, 3)
    assert tap(lambda x: None)(t) is t


def test_tap_with_dict():
    d = {"a": 1}
    assert tap(lambda x: None)(d) is d


def test_tap_with_set():
    s = {1, 2, 3}
    assert tap(lambda x: None)(s) is s


def test_tap_with_callable():
    fn = lambda x: x
    assert tap(lambda x: None)(fn) is fn


# ===========================================================================
# tap returns a callable
# ===========================================================================

def test_tap_returns_callable():
    assert callable(tap(lambda x: None))


def test_tap_preserves_wraps_name():
    def my_logger(x):
        pass

    assert tap(my_logger).__name__ == "my_logger"


def test_tap_preserves_wraps_doc():
    def my_logger(x):
        """Log the value."""
        pass

    assert "Log the value" in (tap(my_logger).__doc__ or "")
