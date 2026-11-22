"""
equals — pytest test suite

Tests derived from SPEC.md. Covers:
  equals      — primitive value equality, object identity, NaN
  equals_to   — curried predicate factory
  deep_equals — nested dicts, lists, tuples, sets, objects, circular refs, NaN
"""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "equals_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

equals = _mod.equals
equals_to = _mod.equals_to
deep_equals = _mod.deep_equals

# camelCase aliases
equalsTo = _mod.equalsTo
deepEquals = _mod.deepEquals


# ===========================================================================
# equals — primitives (value equality)
# ===========================================================================

def test_equals_int_same_value():
    assert equals(5, 5) is True


def test_equals_int_different_value():
    assert equals(5, 3) is False


def test_equals_float_same():
    assert equals(3.14, 3.14) is True


def test_equals_float_different():
    assert equals(1.0, 2.0) is False


def test_equals_string_same():
    assert equals("hello", "hello") is True


def test_equals_string_different():
    assert equals("hello", "world") is False


def test_equals_bool_true_true():
    assert equals(True, True) is True


def test_equals_bool_false_false():
    assert equals(False, False) is True


def test_equals_bool_true_false():
    assert equals(True, False) is False


def test_equals_none_none():
    assert equals(None, None) is True


def test_equals_none_zero():
    assert equals(None, 0) is False


def test_equals_none_false():
    assert equals(None, False) is False


def test_equals_bytes_same():
    assert equals(b"abc", b"abc") is True


def test_equals_bytes_different():
    assert equals(b"abc", b"xyz") is False


# ===========================================================================
# equals — NaN: NaN equals NaN (spec override of IEEE 754)
# ===========================================================================

def test_equals_nan_nan():
    nan = float("nan")
    assert equals(nan, nan) is True


def test_equals_nan_nan_distinct_objects():
    assert equals(float("nan"), float("nan")) is True


def test_equals_nan_zero():
    assert equals(float("nan"), 0.0) is False


def test_equals_nan_none():
    assert equals(float("nan"), None) is False


# ===========================================================================
# equals — objects: identity (reference) equality
# ===========================================================================

def test_equals_same_dict_reference():
    d = {"x": 1}
    assert equals(d, d) is True


def test_equals_different_dicts_same_content():
    assert equals({"x": 1}, {"x": 1}) is False


def test_equals_same_list_reference():
    lst = [1, 2, 3]
    assert equals(lst, lst) is True


def test_equals_different_lists_same_content():
    assert equals([1, 2], [1, 2]) is False


def test_equals_same_object_reference():
    class Foo:
        pass
    obj = Foo()
    assert equals(obj, obj) is True


def test_equals_different_objects_same_attrs():
    class Foo:
        def __init__(self, x: int) -> None:
            self.x = x
    assert equals(Foo(1), Foo(1)) is False


# ===========================================================================
# equals — cross-type
# ===========================================================================

def test_equals_int_vs_bool():
    # A boolean is not a number (is-type spec), as in TypeScript (true !== 1) and Go
    # (different types), even though Python's own == says True == 1. Changed 22 Nov 2026
    # so equals and deep_equals agree (deepEq_agrees_with_equals in proofs/lean).
    assert equals(True, 1) is False
    assert equals(1, 1.0) is True


def test_equals_int_vs_float():
    assert equals(1, 1.0) is True  # 1 == 1.0 in Python


def test_equals_string_vs_int():
    assert equals("1", 1) is False


# ===========================================================================
# equals_to (equalsTo) — curried predicate
# ===========================================================================

def test_equals_to_match():
    assert equals_to(5)(5) is True


def test_equals_to_no_match():
    assert equals_to(5)(3) is False


def test_equals_to_string():
    assert equals_to("admin")("admin") is True


def test_equals_to_string_no_match():
    assert equals_to("admin")("user") is False


def test_equals_to_none():
    assert equals_to(None)(None) is True


def test_equals_to_none_vs_zero():
    assert equals_to(None)(0) is False


def test_equals_to_returns_callable():
    pred = equals_to(42)
    assert callable(pred)


def test_equals_to_usable_in_filter():
    result = list(filter(equals_to(5), [3, 5, 7, 5]))
    assert result == [5, 5]


def test_equals_to_nan():
    nan = float("nan")
    assert equals_to(nan)(float("nan")) is True


def test_equals_to_object_identity():
    d = {"x": 1}
    pred = equals_to(d)
    assert pred(d) is True
    assert pred({"x": 1}) is False


# camelCase alias
def test_equalsTo_alias():
    assert equalsTo(10)(10) is True
    assert equalsTo(10)(99) is False


# ===========================================================================
# deep_equals — primitives
# ===========================================================================

def test_deep_equals_int():
    assert deep_equals(5, 5) is True


def test_deep_equals_int_different():
    assert deep_equals(5, 6) is False


def test_deep_equals_string():
    assert deep_equals("hello", "hello") is True


def test_deep_equals_none_none():
    assert deep_equals(None, None) is True


def test_deep_equals_none_zero():
    assert deep_equals(None, 0) is False


def test_deep_equals_bool():
    assert deep_equals(True, True) is True
    assert deep_equals(True, False) is False


# ===========================================================================
# deep_equals — NaN
# ===========================================================================

def test_deep_equals_nan_nan():
    assert deep_equals(float("nan"), float("nan")) is True


def test_deep_equals_nan_zero():
    assert deep_equals(float("nan"), 0.0) is False


# ===========================================================================
# deep_equals — type mismatch
# ===========================================================================

def test_deep_equals_list_vs_tuple():
    assert deep_equals([1, 2], (1, 2)) is False


def test_deep_equals_dict_vs_list():
    assert deep_equals({}, []) is False


def test_deep_equals_int_vs_string():
    assert deep_equals(1, "1") is False


def test_deep_equals_none_vs_false():
    assert deep_equals(None, False) is False


# ===========================================================================
# deep_equals — flat dicts
# ===========================================================================

def test_deep_equals_empty_dicts():
    assert deep_equals({}, {}) is True


def test_deep_equals_same_flat_dict():
    assert deep_equals({"a": 1, "b": 2}, {"a": 1, "b": 2}) is True


def test_deep_equals_flat_dict_different_value():
    assert deep_equals({"a": 1}, {"a": 2}) is False


def test_deep_equals_flat_dict_missing_key():
    assert deep_equals({"a": 1, "b": 2}, {"a": 1}) is False


def test_deep_equals_flat_dict_extra_key():
    assert deep_equals({"a": 1}, {"a": 1, "b": 2}) is False


# ===========================================================================
# deep_equals — nested dicts
# ===========================================================================

def test_deep_equals_nested_dict_equal():
    assert deep_equals({"a": {"b": 1}}, {"a": {"b": 1}}) is True


def test_deep_equals_nested_dict_different():
    assert deep_equals({"a": {"b": 1}}, {"a": {"b": 2}}) is False


def test_deep_equals_deeply_nested():
    a = {"x": {"y": {"z": 42}}}
    b = {"x": {"y": {"z": 42}}}
    assert deep_equals(a, b) is True


def test_deep_equals_deeply_nested_different():
    a = {"x": {"y": {"z": 42}}}
    b = {"x": {"y": {"z": 99}}}
    assert deep_equals(a, b) is False


# ===========================================================================
# deep_equals — lists
# ===========================================================================

def test_deep_equals_empty_lists():
    assert deep_equals([], []) is True


def test_deep_equals_flat_list_equal():
    assert deep_equals([1, 2, 3], [1, 2, 3]) is True


def test_deep_equals_flat_list_different():
    assert deep_equals([1, 2, 3], [1, 2, 4]) is False


def test_deep_equals_list_different_length():
    assert deep_equals([1, 2], [1, 2, 3]) is False


def test_deep_equals_nested_list():
    assert deep_equals([[1, 2], [3, 4]], [[1, 2], [3, 4]]) is True


def test_deep_equals_nested_list_different():
    assert deep_equals([[1, 2], [3, 4]], [[1, 2], [3, 5]]) is False


def test_deep_equals_list_with_none():
    assert deep_equals([None, 1], [None, 1]) is True
    assert deep_equals([None, 1], [None, 2]) is False


# ===========================================================================
# deep_equals — tuples
# ===========================================================================

def test_deep_equals_empty_tuples():
    assert deep_equals((), ()) is True


def test_deep_equals_tuple_equal():
    assert deep_equals((1, 2, 3), (1, 2, 3)) is True


def test_deep_equals_tuple_different():
    assert deep_equals((1, 2), (1, 3)) is False


def test_deep_equals_nested_tuple():
    assert deep_equals(((1, 2), (3, 4)), ((1, 2), (3, 4))) is True


# ===========================================================================
# deep_equals — sets
# ===========================================================================

def test_deep_equals_empty_sets():
    assert deep_equals(set(), set()) is True


def test_deep_equals_sets_equal():
    assert deep_equals({1, 2, 3}, {3, 1, 2}) is True


def test_deep_equals_sets_different():
    assert deep_equals({1, 2}, {1, 3}) is False


def test_deep_equals_frozensets_equal():
    assert deep_equals(frozenset([1, 2]), frozenset([2, 1])) is True


# ===========================================================================
# deep_equals — mixed structures
# ===========================================================================

def test_deep_equals_dict_with_list_values():
    a = {"items": [1, 2, 3]}
    b = {"items": [1, 2, 3]}
    assert deep_equals(a, b) is True


def test_deep_equals_dict_with_list_values_different():
    a = {"items": [1, 2, 3]}
    b = {"items": [1, 2, 4]}
    assert deep_equals(a, b) is False


def test_deep_equals_list_with_dict_elements():
    a = [{"x": 1}, {"x": 2}]
    b = [{"x": 1}, {"x": 2}]
    assert deep_equals(a, b) is True


def test_deep_equals_complex_nested():
    a = {"users": [{"name": "alice", "score": 10}, {"name": "bob", "score": 20}]}
    b = {"users": [{"name": "alice", "score": 10}, {"name": "bob", "score": 20}]}
    assert deep_equals(a, b) is True


def test_deep_equals_complex_nested_different():
    a = {"users": [{"name": "alice", "score": 10}]}
    b = {"users": [{"name": "alice", "score": 99}]}
    assert deep_equals(a, b) is False


# ===========================================================================
# deep_equals — objects with __dict__
# ===========================================================================

def test_deep_equals_simple_objects_equal():
    class Point:
        def __init__(self, x: int, y: int) -> None:
            self.x = x
            self.y = y

    assert deep_equals(Point(1, 2), Point(1, 2)) is True


def test_deep_equals_simple_objects_different():
    class Point:
        def __init__(self, x: int, y: int) -> None:
            self.x = x
            self.y = y

    assert deep_equals(Point(1, 2), Point(1, 3)) is False


def test_deep_equals_different_classes_same_attrs():
    class A:
        def __init__(self) -> None:
            self.x = 1

    class B:
        def __init__(self) -> None:
            self.x = 1

    # Different types → False
    assert deep_equals(A(), B()) is False


# ===========================================================================
# deep_equals — circular references (must not infinite loop)
# ===========================================================================

def test_deep_equals_circular_dict_same_object():
    a: dict = {"x": 1}
    a["self"] = a  # type: ignore[assignment]
    assert deep_equals(a, a) is True


def test_deep_equals_circular_dicts_equal_structure():
    a: dict = {"x": 1}
    a["self"] = a  # type: ignore[assignment]
    b: dict = {"x": 1}
    b["self"] = b  # type: ignore[assignment]
    # Both have same circular structure — should not infinite loop
    result = deep_equals(a, b)
    assert isinstance(result, bool)  # just must terminate


def test_deep_equals_circular_list_same_object():
    a: list = [1, 2]
    a.append(a)  # type: ignore[arg-type]
    assert deep_equals(a, a) is True


def test_deep_equals_circular_list_equal_structure():
    a: list = [1, 2]
    a.append(a)  # type: ignore[arg-type]
    b: list = [1, 2]
    b.append(b)  # type: ignore[arg-type]
    result = deep_equals(a, b)
    assert isinstance(result, bool)


def test_deep_equals_cross_circular_no_hang():
    a: dict = {"v": 1}
    b: dict = {"v": 1}
    a["other"] = b  # type: ignore[assignment]
    b["other"] = a  # type: ignore[assignment]
    result = deep_equals(a, b)
    assert isinstance(result, bool)


# ===========================================================================
# deepEquals camelCase alias
# ===========================================================================

def test_deepEquals_alias_equal():
    assert deepEquals({"a": 1}, {"a": 1}) is True


def test_deepEquals_alias_different():
    assert deepEquals({"a": 1}, {"a": 2}) is False


# Rules proved in proofs/lean (deepEq_*), checked against this code
NAN = float("nan")


def test_lean_deep_equals_agrees_with_equals_on_single_values():
    """deepEq_agrees_with_equals: the two must never disagree on one value."""
    values = [1, 1.0, True, False, 0, 0.0, NAN, "1", None, -0.0]
    for a in values:
        for b in values:
            assert deep_equals(a, b) == equals(a, b), (a, b)


def test_lean_one_equals_one_point_zero_but_not_true():
    assert equals(1, 1.0) and deep_equals(1, 1.0)
    assert not equals(True, 1) and not deep_equals(True, 1)
    assert not deep_equals([True], [1]) and deep_equals([1], [1.0])


def test_lean_deep_equals_is_symmetric():
    samples = [{"a": 1}, {"a": 1, "b": 2}, [1, [2]], [1, [2.0]], {"x": [NAN]}, None, "s", (1,)]
    for a in samples:
        for b in samples:
            assert deep_equals(a, b) == deep_equals(b, a), (a, b)


def test_lean_extra_key_on_either_side_is_not_equal():
    assert not deep_equals({"a": 1}, {"a": 1, "b": 2})
    assert not deep_equals({"a": 1, "b": 2}, {"a": 1})


def test_lean_nan_inside_a_list_and_key_order():
    assert deep_equals({"x": [NAN]}, {"x": [NAN]})
    assert deep_equals({"a": 1, "b": 2}, {"b": 2, "a": 1})
