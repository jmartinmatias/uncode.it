"""Tests for the is_type primitive."""

import importlib.util
import os

import pytest

# ---------------------------------------------------------------------------
# Import module from __init__.py (hyphenated parent dirs require this)
# ---------------------------------------------------------------------------
_spec = importlib.util.spec_from_file_location(
    "is_type_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)  # type: ignore[union-attr]

# Import Pair from the pair module (canonical definition)
_pair_spec = importlib.util.spec_from_file_location(
    "pair_module",
    os.path.join(os.path.dirname(__file__), "..", "pair", "__init__.py"),
)
_pair_mod = importlib.util.module_from_spec(_pair_spec)
_pair_spec.loader.exec_module(_pair_mod)  # type: ignore[union-attr]
Pair = _pair_mod.Pair

is_type = _mod.is_type
is_number = _mod.is_number
is_string = _mod.is_string
is_bool = _mod.is_bool
is_function = _mod.is_function
is_list = _mod.is_list
is_pair = _mod.is_pair
is_nothing_type = _mod.is_nothing_type


# ---------------------------------------------------------------------------
# is_type — tag dispatch
# ---------------------------------------------------------------------------

class TestIsType:
    @pytest.mark.parametrize("value,expected", [
        # nothing
        (None, "nothing"),
        # boolean — must resolve before number (bool subclasses int)
        (True, "boolean"),
        (False, "boolean"),
        # numbers
        (42, "number"),
        (0, "number"),
        (-7, "number"),
        (3.14, "number"),
        (0.0, "number"),
        (-1.5, "number"),
        # strings
        ("hi", "string"),
        ("", "string"),
        ("42", "string"),
        # pairs
        (Pair(1, 2), "pair"),
        (Pair("a", "b"), "pair"),
        (Pair(None, None), "pair"),
        # lists
        ([], "list"),
        ([1, 2, 3], "list"),
        # functions / callables
        (lambda x: x, "function"),
        (len, "function"),
        (int, "function"),           # types are callable
        # objects (dicts and arbitrary objects)
        ({}, "object"),
        ({"a": 1}, "object"),
    ])
    def test_is_type_returns_correct_tag(self, value, expected):
        assert is_type(value) == expected

    def test_callable_class_instance_is_function(self):
        class Adder:
            def __call__(self, x):
                return x + 1

        assert is_type(Adder()) == "function"

    def test_dict_is_object_not_function(self):
        # dict is not callable
        assert is_type({"key": "value"}) == "object"

    def test_bool_is_not_number(self):
        # bool subclasses int — must be "boolean", never "number"
        assert is_type(True) != "number"
        assert is_type(False) != "number"

    def test_pair_of_pairs(self):
        nested = Pair(Pair(1, 2), Pair(3, 4))
        assert is_type(nested) == "pair"


# ---------------------------------------------------------------------------
# is_number
# ---------------------------------------------------------------------------

class TestIsNumber:
    @pytest.mark.parametrize("value,expected", [
        (0, True),
        (42, True),
        (-7, True),
        (3.14, True),
        (0.0, True),
        (True, False),    # bool is not number
        (False, False),
        ("42", False),
        (None, False),
        ([], False),
    ])
    def test_is_number(self, value, expected):
        assert is_number(value) == expected


# ---------------------------------------------------------------------------
# is_string
# ---------------------------------------------------------------------------

class TestIsString:
    @pytest.mark.parametrize("value,expected", [
        ("hello", True),
        ("", True),
        ("0", True),
        (0, False),
        (True, False),
        (None, False),
        ([], False),
    ])
    def test_is_string(self, value, expected):
        assert is_string(value) == expected


# ---------------------------------------------------------------------------
# is_bool
# ---------------------------------------------------------------------------

class TestIsBool:
    @pytest.mark.parametrize("value,expected", [
        (True, True),
        (False, True),
        (1, False),       # int is not bool
        (0, False),
        ("true", False),
        (None, False),
    ])
    def test_is_bool(self, value, expected):
        assert is_bool(value) == expected


# ---------------------------------------------------------------------------
# is_function
# ---------------------------------------------------------------------------

class TestIsFunction:
    def test_lambda_is_function(self):
        assert is_function(lambda x: x) is True

    def test_builtin_is_function(self):
        assert is_function(len) is True
        assert is_function(print) is True

    def test_def_function_is_function(self):
        def add(a, b):
            return a + b
        assert is_function(add) is True

    def test_callable_instance_is_function(self):
        class Multiplier:
            def __call__(self, x):
                return x * 2
        assert is_function(Multiplier()) is True

    @pytest.mark.parametrize("value", [42, "fn", None, True, [], {}])
    def test_non_callables_are_not_functions(self, value):
        assert is_function(value) is False


# ---------------------------------------------------------------------------
# is_list
# ---------------------------------------------------------------------------

class TestIsList:
    @pytest.mark.parametrize("value,expected", [
        ([], True),
        ([1, 2, 3], True),
        ([None], True),
        ((), False),        # tuple is not a list
        ({}, False),
        ("list", False),
        (None, False),
    ])
    def test_is_list(self, value, expected):
        assert is_list(value) == expected


# ---------------------------------------------------------------------------
# is_pair
# ---------------------------------------------------------------------------

class TestIsPair:
    def test_pair_is_pair(self):
        assert is_pair(Pair(1, 2)) is True

    def test_pair_with_mixed_types(self):
        assert is_pair(Pair("a", 99)) is True

    def test_plain_tuple_is_not_pair(self):
        assert is_pair((1, 2)) is False

    @pytest.mark.parametrize("value", [42, "pair", None, [], {}])
    def test_non_pairs(self, value):
        assert is_pair(value) is False


# ---------------------------------------------------------------------------
# is_nothing_type
# ---------------------------------------------------------------------------

class TestIsNothingType:
    def test_none_is_nothing(self):
        assert is_nothing_type(None) is True

    @pytest.mark.parametrize("value", [0, "", False, [], {}, Pair(None, None)])
    def test_falsy_non_none_is_not_nothing(self, value):
        assert is_nothing_type(value) is False

    def test_zero_is_not_nothing(self):
        assert is_nothing_type(0) is False

    def test_empty_string_is_not_nothing(self):
        assert is_nothing_type("") is False

    def test_false_is_not_nothing(self):
        assert is_nothing_type(False) is False


# ---------------------------------------------------------------------------
# Spec equivalence: each predicate ≡ is_type(x) == tag
# ---------------------------------------------------------------------------

class TestPredicatesMatchIsType:
    """Each is_X predicate must agree with is_type for all sample values."""

    SAMPLES = [
        None, True, False, 0, 1, 3.14, "", "hi", [], [1], {}, {"a": 1},
        Pair(1, 2), lambda x: x, len,
    ]

    def test_is_number_consistent(self):
        for v in self.SAMPLES:
            assert is_number(v) == (is_type(v) == "number"), f"Mismatch for {v!r}"

    def test_is_string_consistent(self):
        for v in self.SAMPLES:
            assert is_string(v) == (is_type(v) == "string"), f"Mismatch for {v!r}"

    def test_is_bool_consistent(self):
        for v in self.SAMPLES:
            assert is_bool(v) == (is_type(v) == "boolean"), f"Mismatch for {v!r}"

    def test_is_function_consistent(self):
        for v in self.SAMPLES:
            assert is_function(v) == (is_type(v) == "function"), f"Mismatch for {v!r}"

    def test_is_list_consistent(self):
        for v in self.SAMPLES:
            assert is_list(v) == (is_type(v) == "list"), f"Mismatch for {v!r}"

    def test_is_pair_consistent(self):
        for v in self.SAMPLES:
            assert is_pair(v) == (is_type(v) == "pair"), f"Mismatch for {v!r}"

    def test_is_nothing_type_consistent(self):
        for v in self.SAMPLES:
            assert is_nothing_type(v) == (is_type(v) == "nothing"), f"Mismatch for {v!r}"


def test_half_a_pair_is_not_a_pair():
    # found by a mutation sweep (29 Nov 2026): no test looked at an object with only one of the two
    class Half:
        fst = 1
    assert is_type(Half()) != is_type(Pair(1, 2))
