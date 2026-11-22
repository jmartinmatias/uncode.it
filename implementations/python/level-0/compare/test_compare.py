"""Tests for the `compare` Level-0 primitive."""

import importlib.util
import os

import pytest

# `level-0` contains a hyphen, so standard import syntax won't work.
# Load the module directly from its file path.
_spec = importlib.util.spec_from_file_location(
    "compare_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

compare = _mod.compare
compare_by = _mod.compare_by
reverse_compare = _mod.reverse_compare


# ---------------------------------------------------------------------------
# compare — basic ordering
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("a, b, expected", [
    (1,   2,   -1),
    (2,   1,    1),
    (1,   1,    0),
    (0,   0,    0),
    (-1,  0,   -1),
    (0,  -1,    1),
    (-5, -3,   -1),
    (-3, -5,    1),
    (100, 100,  0),
])
def test_should_return_correct_ordering_for_numbers(a, b, expected):
    assert compare(a, b) == expected


@pytest.mark.parametrize("a, b, expected", [
    ("apple",  "banana", -1),
    ("banana", "apple",   1),
    ("apple",  "apple",   0),
    ("",       "a",      -1),
    ("a",      "",        1),
    ("",       "",        0),
    ("z",      "a",       1),
])
def test_should_return_correct_ordering_for_strings(a, b, expected):
    assert compare(a, b) == expected


def test_should_return_minus_one_when_a_less_than_b():
    assert compare(3, 7) == -1


def test_should_return_zero_when_a_equals_b():
    assert compare(42, 42) == 0


def test_should_return_one_when_a_greater_than_b():
    assert compare(7, 3) == 1


# ---------------------------------------------------------------------------
# compare — mathematical properties
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("a, b", [
    (1, 2), (2, 1), (1, 1), ("a", "b"), ("b", "a"), ("x", "x"),
])
def test_should_be_consistent_antisymmetric(a, b):
    """If compare(a, b) == -1 then compare(b, a) == 1, and vice versa."""
    result = compare(a, b)
    opposite = compare(b, a)
    if result == -1:
        assert opposite == 1
    elif result == 1:
        assert opposite == -1
    else:
        assert opposite == 0


@pytest.mark.parametrize("a, b, c", [
    (1, 2, 3),
    (1, 1, 2),
    ("a", "b", "c"),
    (-10, 0, 10),
])
def test_should_be_transitive(a, b, c):
    """If a < b and b < c then a < c."""
    ab = compare(a, b)
    bc = compare(b, c)
    ac = compare(a, c)
    if ab == -1 and bc == -1:
        assert ac == -1, f"Transitivity failed: {a} < {b} < {c} but compare({a},{c}) = {ac}"


def test_should_only_return_values_in_set_minus_one_zero_one():
    for a, b in [(1, 2), (2, 1), (1, 1), ("x", "y"), ("y", "x"), ("z", "z")]:
        result = compare(a, b)
        assert result in (-1, 0, 1), f"compare({a!r}, {b!r}) returned {result!r}"


# ---------------------------------------------------------------------------
# compare_by — key-derived comparator
# ---------------------------------------------------------------------------

def test_should_return_callable_from_compare_by():
    cmp = compare_by(lambda x: x)
    assert callable(cmp)


@pytest.mark.parametrize("a, b, key_fn, expected", [
    ({"age": 10}, {"age": 20}, lambda x: x["age"], -1),
    ({"age": 20}, {"age": 10}, lambda x: x["age"],  1),
    ({"age": 15}, {"age": 15}, lambda x: x["age"],  0),
    ("apple",  "fig",  len,   1),   # len("apple")=5, len("fig")=3 → 1
    ("fig",    "apple", len, -1),   # len("fig")=3, len("apple")=5 → -1
    ("cat",    "dog",  len,  0),    # both length 3
])
def test_should_compare_by_derived_key(a, b, key_fn, expected):
    cmp = compare_by(key_fn)
    assert cmp(a, b) == expected


def test_should_compare_by_age_field():
    by_age = compare_by(lambda x: x["age"])
    alice = {"name": "Alice", "age": 30}
    bob   = {"name": "Bob",   "age": 25}
    assert by_age(alice, bob) == 1   # 30 > 25
    assert by_age(bob, alice) == -1  # 25 < 30


def test_should_compare_by_string_length():
    by_len = compare_by(len)
    assert by_len("hi", "hello") == -1
    assert by_len("hello", "hi")  == 1
    assert by_len("foo", "bar")   == 0


def test_should_be_equivalent_to_compare_on_derived_values():
    """compare_by(fn)(a, b) ≡ compare(fn(a), fn(b))."""
    fn = lambda x: x * 2
    for a, b in [(1, 2), (3, 3), (5, 4)]:
        assert compare_by(fn)(a, b) == compare(fn(a), fn(b))


def test_should_work_with_negative_transform():
    """compare_by with negation produces reversed numeric order."""
    by_neg = compare_by(lambda x: -x)
    assert by_neg(1, 2) == 1   # -1 > -2
    assert by_neg(2, 1) == -1
    assert by_neg(3, 3) == 0


def test_should_sort_list_using_compare_by():
    from functools import cmp_to_key
    items = [{"v": 3}, {"v": 1}, {"v": 2}]
    by_v = compare_by(lambda x: x["v"])
    result = sorted(items, key=cmp_to_key(by_v))
    assert [x["v"] for x in result] == [1, 2, 3]


# ---------------------------------------------------------------------------
# reverse_compare — flipped ordering
# ---------------------------------------------------------------------------

def test_should_return_callable_from_reverse_compare():
    rev = reverse_compare(compare)
    assert callable(rev)


@pytest.mark.parametrize("a, b, expected", [
    (1, 2,  1),   # compare(1,2)=-1 → reversed → 1
    (2, 1, -1),   # compare(2,1)=1  → reversed → -1
    (1, 1,  0),   # compare(1,1)=0  → reversed → 0
])
def test_should_reverse_numeric_ordering(a, b, expected):
    rev = reverse_compare(compare)
    assert rev(a, b) == expected


@pytest.mark.parametrize("a, b, expected", [
    ("apple",  "banana",  1),
    ("banana", "apple",  -1),
    ("apple",  "apple",   0),
])
def test_should_reverse_string_ordering(a, b, expected):
    rev = reverse_compare(compare)
    assert rev(a, b) == expected


def test_should_satisfy_reverse_definition():
    """reverse_compare(cmp)(a, b) ≡ cmp(b, a)."""
    for a, b in [(1, 2), (3, 3), (5, 4), ("x", "y")]:
        assert reverse_compare(compare)(a, b) == compare(b, a)


def test_should_double_reverse_equal_original():
    """Applying reverse_compare twice returns the original ordering."""
    double_rev = reverse_compare(reverse_compare(compare))
    for a, b in [(1, 2), (2, 1), (7, 7), ("a", "z"), ("z", "a")]:
        assert double_rev(a, b) == compare(a, b)


def test_should_sort_descending_with_reverse_compare():
    from functools import cmp_to_key
    nums = [3, 1, 4, 1, 5, 9, 2, 6]
    result = sorted(nums, key=cmp_to_key(reverse_compare(compare)))
    assert result == sorted(nums, reverse=True)


def test_should_combine_compare_by_and_reverse_compare():
    """Reverse a key-based comparator to sort by field descending."""
    from functools import cmp_to_key
    items = [{"score": 10}, {"score": 30}, {"score": 20}]
    by_score_desc = reverse_compare(compare_by(lambda x: x["score"]))
    result = sorted(items, key=cmp_to_key(by_score_desc))
    assert [x["score"] for x in result] == [30, 20, 10]


# S11 and S12: NaN goes last (spec, 22 Nov 2026; proved sound in proofs/lean, nanLast_*)
NAN = float("nan")


@pytest.mark.parametrize("a, b, expected", [
    (NAN, 1, 1),
    (1, NAN, -1),
    (NAN, float("inf"), 1),
    (float("-inf"), NAN, -1),
    (NAN, NAN, 0),
    (NAN, 0.5, 1),
])
def test_should_put_nan_after_every_number(a, b, expected):
    assert compare(a, b) == expected


def test_should_stay_consistent_with_nan():
    """If compare(a, b) is -1 then compare(b, a) is 1, NaN included."""
    for a in [NAN, -1.5, 0, 2, float("inf")]:
        for b in [NAN, -1.5, 0, 2, float("inf")]:
            assert compare(a, b) == -compare(b, a)


def test_should_sort_a_list_holding_nan():
    from functools import cmp_to_key
    result = sorted([3, NAN, 1, 2], key=cmp_to_key(compare))
    assert result[:3] == [1, 2, 3] and result[3] != result[3]
    result = sorted([NAN, 2, NAN, 1], key=cmp_to_key(compare))
    assert result[:2] == [1, 2] and all(x != x for x in result[2:])


def test_should_put_nan_first_when_reversed():
    from functools import cmp_to_key
    result = sorted([3, NAN, 1], key=cmp_to_key(reverse_compare(compare)))
    assert result[0] != result[0] and result[1:] == [3, 1]


# S13: strings by code point (shared with TypeScript and Go, 22 Nov 2026)
@pytest.mark.parametrize("a, b, expected", [
    ("\uff61", "\U0001F600", -1),
    ("\U0001F600", "\uff61", 1),
    ("a\U0001F600", "a\U0001F600b", -1),
    ("\U0001F600", "\U0001F600", 0),
])
def test_should_compare_strings_by_code_point(a, b, expected):
    assert compare(a, b) == expected


def test_should_sort_strings_by_code_point():
    from functools import cmp_to_key
    assert sorted(["\U0001F600", "\uff61", "a"], key=cmp_to_key(compare)) == ["a", "\uff61", "\U0001F600"]

