"""
clone — pytest test suite

Tests derived from SPEC.md. Covers: primitives, dicts, lists, tuples,
sets, datetime, re.Pattern, circular references, functions, empty
structures, class instances, and mutation isolation.
"""

import importlib.util
import os
import re
from datetime import date, datetime

import pytest

# ---------------------------------------------------------------------------
# Import the module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "clone_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]
clone = _mod.clone


# ---------------------------------------------------------------------------
# S1: dict — new reference
# ---------------------------------------------------------------------------
def test_dict_new_reference():
    a = {"x": 1}
    b = clone(a)
    assert b is not a
    assert b["x"] == 1


# ---------------------------------------------------------------------------
# S2: Deep clone — nested dicts are independent
# ---------------------------------------------------------------------------
def test_deep_clone_nested_dicts_independent():
    a = {"x": {"y": 1}}
    b = clone(a)
    b["x"]["y"] = 99
    assert a["x"]["y"] == 1


# ---------------------------------------------------------------------------
# S3: List (Array equivalent)
# ---------------------------------------------------------------------------
def test_list_deep_clone():
    a = [1, [2, 3]]
    b = clone(a)
    b[1].append(4)
    assert a[1] == [2, 3]


def test_list_new_reference():
    a = [1, 2, 3]
    b = clone(a)
    assert b is not a
    assert b == [1, 2, 3]


# ---------------------------------------------------------------------------
# S4: Primitives — returned as-is
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("value", [42, 3.14, "hello", True, False, None])
def test_primitives_pass_through(value):
    assert clone(value) is value or clone(value) == value


def test_clone_int():
    assert clone(42) == 42


def test_clone_string():
    assert clone("hello") == "hello"


def test_clone_bool_true():
    assert clone(True) is True


def test_clone_bool_false():
    assert clone(False) is False


def test_clone_none():
    assert clone(None) is None


def test_clone_float():
    assert clone(3.14) == 3.14


def test_clone_bytes():
    b = b"hello"
    assert clone(b) == b


# ---------------------------------------------------------------------------
# S5: datetime
# ---------------------------------------------------------------------------
def test_datetime_clone_is_new_object():
    d = datetime(2026, 2, 20, 12, 0, 0)
    c = clone(d)
    assert c is not d
    assert c == d


def test_datetime_mutation_independent():
    import copy as _copy
    d = datetime(2026, 2, 20)
    c = clone(d)
    # datetime is immutable in Python; verify it's a distinct object with same value
    assert c.year == 2026
    assert c is not d


def test_date_clone():
    d = date(2026, 2, 20)
    c = clone(d)
    assert c == d
    assert c is not d


# ---------------------------------------------------------------------------
# S6: re.Pattern
# ---------------------------------------------------------------------------
def test_regexp_clone_new_reference():
    r = re.compile(r"test", re.IGNORECASE)
    c = clone(r)
    assert c is not r


def test_regexp_preserves_pattern():
    r = re.compile(r"test", re.IGNORECASE)
    c = clone(r)
    assert c.pattern == "test"


def test_regexp_preserves_flags():
    r = re.compile(r"test", re.IGNORECASE | re.MULTILINE)
    c = clone(r)
    assert c.flags & re.IGNORECASE
    assert c.flags & re.MULTILINE


def test_regexp_works_as_expected():
    r = re.compile(r"\d+")
    c = clone(r)
    assert c.findall("abc 123 def 456") == ["123", "456"]


# ---------------------------------------------------------------------------
# S7: Circular references — no infinite loop, preserved
# ---------------------------------------------------------------------------
def test_circular_reference_no_infinite_loop():
    a: dict = {"x": 1}
    a["self"] = a  # type: ignore[assignment]
    b = clone(a)
    assert b["self"] is b


def test_circular_reference_independent_from_original():
    a: dict = {"x": 1}
    a["self"] = a  # type: ignore[assignment]
    b = clone(a)
    assert b["self"] is not a


def test_circular_list():
    a: list = [1, 2]
    a.append(a)
    b = clone(a)
    assert b[2] is b
    assert b[2] is not a


# ---------------------------------------------------------------------------
# S8: Mutation of clone doesn't affect original
# ---------------------------------------------------------------------------
def test_mutation_of_clone_does_not_affect_original():
    a = {"items": [1, 2], "nested": {"deep": True}}
    b = clone(a)
    b["items"].append(3)
    b["nested"]["deep"] = False
    assert a["items"] == [1, 2]
    assert a["nested"]["deep"] is True


def test_deeply_nested_mutation_isolation():
    a = {"a": {"b": {"c": {"d": 1}}}}
    b = clone(a)
    b["a"]["b"]["c"]["d"] = 999
    assert a["a"]["b"]["c"]["d"] == 1


# ---------------------------------------------------------------------------
# S9: Functions — returned as-is
# ---------------------------------------------------------------------------
def test_function_returned_as_is():
    fn = lambda x: x * 2
    assert clone(fn) is fn


def test_builtin_function_returned_as_is():
    assert clone(len) is len


# ---------------------------------------------------------------------------
# S10: Empty structures
# ---------------------------------------------------------------------------
def test_empty_dict():
    c = clone({})
    assert isinstance(c, dict)
    assert len(c) == 0


def test_empty_list():
    c = clone([])
    assert isinstance(c, list)
    assert len(c) == 0


def test_empty_tuple():
    c = clone(())
    assert isinstance(c, tuple)
    assert len(c) == 0


def test_empty_set():
    c = clone(set())
    assert isinstance(c, set)
    assert len(c) == 0


# ---------------------------------------------------------------------------
# S11: dict with nested object values (Map equivalent)
# ---------------------------------------------------------------------------
def test_dict_with_nested_object_values():
    m = {"a": {"x": 1}}
    c = clone(m)
    c["a"]["x"] = 99
    assert m["a"]["x"] == 1


def test_dict_clones_keys_too():
    original_key = "foo"
    a = {original_key: "bar"}
    b = clone(a)
    assert "foo" in b
    assert b["foo"] == "bar"


# ---------------------------------------------------------------------------
# S12: Various key types preserved (no JS Symbols in Python; use int/tuple keys)
# ---------------------------------------------------------------------------
def test_integer_keys_preserved():
    a = {1: "one", 2: "two"}
    b = clone(a)
    assert b[1] == "one"
    assert b[2] == "two"


def test_tuple_keys_preserved():
    a = {(1, 2): "pair"}
    b = clone(a)
    assert b[(1, 2)] == "pair"


# ---------------------------------------------------------------------------
# Additional edge cases
# ---------------------------------------------------------------------------
def test_tuple_elements_cloned():
    inner = [1, 2, 3]
    a = (inner,)
    b = clone(a)
    b[0].append(4)
    assert inner == [1, 2, 3]  # original list unaffected


def test_set_cloned():
    a = {1, 2, 3}
    b = clone(a)
    assert b == {1, 2, 3}
    assert b is not a
    b.add(4)
    assert 4 not in a


def test_mixed_list():
    a = [1, "two", None, True, {"x": 10}]
    b = clone(a)
    b[4]["x"] = 99
    assert a[4]["x"] == 10


def test_class_instance_becomes_plain_dict():
    class Point:
        def __init__(self, x: int, y: int) -> None:
            self.x = x
            self.y = y

    p = Point(3, 4)
    c = clone(p)
    assert isinstance(c, dict)
    assert c["x"] == 3
    assert c["y"] == 4


def test_class_instance_mutation_independent():
    class Box:
        def __init__(self) -> None:
            self.items: list = []

    box = Box()
    box.items.append(1)
    c = clone(box)
    c["items"].append(2)  # type: ignore[index]
    assert box.items == [1]


def test_no_shared_references():
    """No references shared between original and clone (except primitives/functions)."""
    a = {"x": [1, 2, {"deep": True}]}
    b = clone(a)
    assert b is not a
    assert b["x"] is not a["x"]
    assert b["x"][2] is not a["x"][2]
