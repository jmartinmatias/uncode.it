"""Tests for pair — the simplest possible two-element container."""

import pytest

from . import Pair, first, map_pair, pair, second


# ---------------------------------------------------------------------------
# pair() construction
# ---------------------------------------------------------------------------

def test_pair_returns_pair_instance():
    p = pair(1, 2)
    assert isinstance(p, Pair)


@pytest.mark.parametrize("a,b", [
    (1, 2),
    ("hello", "world"),
    (None, None),
    (0, False),
    ([1, 2], {"key": "val"}),
])
def test_pair_accepts_any_types(a, b):
    p = pair(a, b)
    assert first(p) == a
    assert second(p) == b


# ---------------------------------------------------------------------------
# first() / second()
# ---------------------------------------------------------------------------

def test_first_returns_first_element():
    assert first(pair("a", "b")) == "a"


def test_second_returns_second_element():
    assert second(pair("a", "b")) == "b"


def test_first_and_second_are_independent():
    p = pair(42, 99)
    assert first(p) == 42
    assert second(p) == 99


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------

def test_pair_is_immutable():
    p = pair(1, 2)
    with pytest.raises((AttributeError, TypeError)):
        p.fst = 99  # type: ignore[misc]


def test_pair_is_hashable():
    p = pair(1, "x")
    assert hash(p) is not None
    assert {p: "value"}[p] == "value"


# ---------------------------------------------------------------------------
# map_pair()
# ---------------------------------------------------------------------------

def test_map_pair_transforms_both_elements():
    p = pair(2, "hello")
    result = map_pair(lambda x: x * 3, str.upper, p)
    assert first(result) == 6
    assert second(result) == "HELLO"


def test_map_pair_returns_new_pair():
    p = pair(1, 2)
    result = map_pair(lambda x: x, lambda x: x, p)
    assert result is not p
    assert first(result) == first(p)
    assert second(result) == second(p)


def test_map_pair_identity_preserves_values():
    p = pair("foo", 42)
    result = map_pair(lambda x: x, lambda x: x, p)
    assert first(result) == "foo"
    assert second(result) == 42


@pytest.mark.parametrize("a,b,fa,fb,ea,eb", [
    (3, 4, lambda x: x ** 2, lambda x: x + 1, 9, 5),
    ("hi", "world", str.upper, len, "HI", 5),
    (0, [], bool, list, False, []),
])
def test_map_pair_parametrized(a, b, fa, fb, ea, eb):
    result = map_pair(fa, fb, pair(a, b))
    assert first(result) == ea
    assert second(result) == eb


# ---------------------------------------------------------------------------
# Pairs of pairs (tree structure)
# ---------------------------------------------------------------------------

def test_nested_pairs_form_tree():
    tree = pair(pair(1, 2), pair(3, 4))
    assert first(first(tree)) == 1
    assert second(first(tree)) == 2
    assert first(second(tree)) == 3
    assert second(second(tree)) == 4


def test_pair_as_linked_list_head_tail():
    # pair(head, tail) idiom
    lst = pair(1, pair(2, pair(3, None)))
    assert first(lst) == 1
    assert first(second(lst)) == 2
    assert first(second(second(lst))) == 3
    assert second(second(second(lst))) is None


def test_pair_as_key_value():
    kv = pair("name", "Alice")
    assert first(kv) == "name"
    assert second(kv) == "Alice"


# ---------------------------------------------------------------------------
# Functions as values
# ---------------------------------------------------------------------------

def test_pair_can_hold_callables():
    add = lambda x, y: x + y
    mul = lambda x, y: x * y
    ops = pair(add, mul)
    assert first(ops)(2, 3) == 5
    assert second(ops)(2, 3) == 6
