"""
Comprehensive test suite for the option primitive.

Tests all spec-defined behaviors, laws, and edge cases.
30+ scenarios covering Some, Nothing, all operations, and monad laws.
"""

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    Some,
    Nothing,
    NOTHING,
    some,
    nothing,
    none,
    is_some,
    is_nothing,
    is_none,
    unwrap,
    unwrap_or,
    map,
    flat_map,
    filter,
    fold,
    equals,
    from_nullable,
    to_nullable,
)


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------

class TestConstruction:
    def test_some_wraps_integer(self):
        opt = some(42)
        assert isinstance(opt, Some)
        assert opt.value == 42

    def test_some_wraps_string(self):
        opt = some("hello")
        assert isinstance(opt, Some)
        assert opt.value == "hello"

    def test_some_wraps_none_value(self):
        """None is a valid value inside Some"""
        opt = some(None)
        assert isinstance(opt, Some)
        assert opt.value is None

    def test_some_wraps_object(self):
        data = {"key": "value"}
        opt = some(data)
        assert isinstance(opt, Some)
        assert opt.value == data

    def test_some_wraps_function(self):
        fn = lambda x: x + 1
        opt = some(fn)
        assert isinstance(opt, Some)
        assert opt.value is fn

    def test_some_wraps_list(self):
        opt = some([1, 2, 3])
        assert isinstance(opt, Some)
        assert opt.value == [1, 2, 3]

    def test_nothing_creates_empty(self):
        opt = nothing()
        assert isinstance(opt, Nothing)

    def test_none_alias_creates_empty(self):
        opt = none()
        assert isinstance(opt, Nothing)

    def test_nothing_singleton(self):
        """Multiple nothing() calls return same singleton"""
        assert nothing() is NOTHING
        assert none() is NOTHING

    def test_some_immutable(self):
        """Some is frozen dataclass — immutable"""
        opt = some(42)
        with pytest.raises((AttributeError, TypeError)):
            opt.value = 99  # type: ignore


# ---------------------------------------------------------------------------
# is_some / is_nothing
# ---------------------------------------------------------------------------

class TestPredicates:
    @pytest.mark.parametrize("value", [0, "", False, None, [], {}, 42, "hello"])
    def test_is_some_true_for_any_wrapped_value(self, value):
        assert is_some(some(value)) is True

    def test_is_some_false_for_nothing(self):
        assert is_some(nothing()) is False

    def test_is_nothing_true_for_nothing(self):
        assert is_nothing(nothing()) is True

    @pytest.mark.parametrize("value", [0, "", False, None, [], {}, 42])
    def test_is_nothing_false_for_some(self, value):
        assert is_nothing(some(value)) is False

    def test_is_none_alias(self):
        """is_none is alias for is_nothing"""
        assert is_none(nothing()) is True
        assert is_none(some(1)) is False


# ---------------------------------------------------------------------------
# unwrap / unwrap_or
# ---------------------------------------------------------------------------

class TestUnwrap:
    def test_unwrap_some_returns_value(self):
        assert unwrap(some(42)) == 42

    def test_unwrap_some_string(self):
        assert unwrap(some("hello")) == "hello"

    def test_unwrap_none_wrapped_in_some(self):
        """None value inside Some is valid"""
        assert unwrap(some(None)) is None

    def test_unwrap_nothing_raises(self):
        with pytest.raises(ValueError, match="unwrap on Nothing"):
            unwrap(nothing())

    def test_unwrap_or_some_returns_value(self):
        assert unwrap_or(some(42), 0) == 42

    def test_unwrap_or_nothing_returns_default(self):
        assert unwrap_or(nothing(), 0) == 0

    def test_unwrap_or_nothing_returns_string_default(self):
        assert unwrap_or(nothing(), "default") == "default"

    def test_unwrap_or_ignores_default_when_some(self):
        assert unwrap_or(some("real"), "default") == "real"

    def test_unwrap_or_zero_default_not_confused(self):
        """Falsy value in Some should be returned, not default"""
        assert unwrap_or(some(0), 99) == 0

    def test_unwrap_or_false_default_not_confused(self):
        assert unwrap_or(some(False), True) is False


# ---------------------------------------------------------------------------
# map
# ---------------------------------------------------------------------------

class TestMap:
    def test_map_some_applies_function(self):
        result = map(some(5), lambda x: x * 2)
        assert result == some(10)

    def test_map_nothing_stays_nothing(self):
        result = map(nothing(), lambda x: x * 2)
        assert is_nothing(result)

    def test_map_identity_law(self):
        """map(opt, identity) === opt"""
        opt = some(42)
        assert map(opt, lambda x: x) == opt

    def test_map_identity_nothing(self):
        assert is_nothing(map(nothing(), lambda x: x))

    def test_map_chain_composition(self):
        """map(map(opt, f), g) === map(opt, compose(g, f))"""
        opt = some(3)
        double = lambda x: x * 2
        add_one = lambda x: x + 1
        # Two maps
        chained = map(map(opt, double), add_one)
        # Single composed map
        composed = map(opt, lambda x: add_one(double(x)))
        assert chained == composed

    def test_map_string_transform(self):
        result = map(some("hello"), str.upper)
        assert result == some("HELLO")

    def test_map_changes_type(self):
        result = map(some(42), str)
        assert result == some("42")

    def test_map_multiple_times(self):
        opt = some(1)
        result = map(map(map(opt, lambda x: x + 1), lambda x: x * 3), lambda x: x - 2)
        assert result == some(4)  # (1+1)*3-2 = 4


# ---------------------------------------------------------------------------
# flat_map
# ---------------------------------------------------------------------------

class TestFlatMap:
    def test_flat_map_some_returns_fn_result(self):
        result = flat_map(some(5), lambda x: some(x * 2))
        assert result == some(10)

    def test_flat_map_some_fn_returns_nothing(self):
        result = flat_map(some(5), lambda x: nothing())
        assert is_nothing(result)

    def test_flat_map_nothing_stays_nothing(self):
        result = flat_map(nothing(), lambda x: some(x))
        assert is_nothing(result)

    def test_flat_map_right_identity_law(self):
        """flatMap(opt, some) === opt"""
        opt = some(42)
        assert flat_map(opt, some) == opt

    def test_flat_map_left_identity_law(self):
        """flatMap(some(x), f) === f(x)"""
        x = 5
        f = lambda v: some(v * 2)
        assert flat_map(some(x), f) == f(x)

    def test_flat_map_associativity_law(self):
        """flatMap(flatMap(opt, f), g) === flatMap(opt, x => flatMap(f(x), g))"""
        opt = some(3)
        f = lambda x: some(x * 2)
        g = lambda x: some(x + 1)
        left = flat_map(flat_map(opt, f), g)
        right = flat_map(opt, lambda x: flat_map(f(x), g))
        assert left == right

    def test_flat_map_chain(self):
        """Multiple flatMap calls simulate monadic pipeline"""
        # safe_divide_by(n)(x) = x // n if n != 0 else Nothing
        safe_divide_by = lambda n: (lambda x: some(x // n) if n != 0 else nothing())
        result = flat_map(some(10), safe_divide_by(2))  # 10 // 2 = 5
        result = flat_map(result, safe_divide_by(5))    # 5 // 5 = 1
        assert result == some(1)

    def test_flat_map_chain_short_circuits(self):
        # safe_divide_by(0) always returns Nothing (divide by zero guard)
        safe_divide_by = lambda n: (lambda x: some(x // n) if n != 0 else nothing())
        result = flat_map(some(10), safe_divide_by(0))  # divide by zero → Nothing
        result = flat_map(result, safe_divide_by(5))    # never called
        assert is_nothing(result)


# ---------------------------------------------------------------------------
# filter
# ---------------------------------------------------------------------------

class TestFilter:
    def test_filter_some_passes_predicate(self):
        result = filter(some(5), lambda x: x > 3)
        assert result == some(5)

    def test_filter_some_fails_predicate(self):
        result = filter(some(2), lambda x: x > 3)
        assert is_nothing(result)

    def test_filter_nothing_stays_nothing(self):
        result = filter(nothing(), lambda x: x > 3)
        assert is_nothing(result)

    def test_filter_always_true_law(self):
        """filter(opt, always(true)) === opt"""
        opt = some(42)
        assert filter(opt, lambda x: True) == opt

    def test_filter_always_false(self):
        assert is_nothing(filter(some(42), lambda x: False))

    def test_filter_complex_predicate(self):
        is_even_positive = lambda x: x > 0 and x % 2 == 0
        assert filter(some(4), is_even_positive) == some(4)
        assert is_nothing(filter(some(3), is_even_positive))
        assert is_nothing(filter(some(-2), is_even_positive))

    def test_filter_string_predicate(self):
        result = filter(some("hello"), lambda s: len(s) > 3)
        assert result == some("hello")
        result2 = filter(some("hi"), lambda s: len(s) > 3)
        assert is_nothing(result2)


# ---------------------------------------------------------------------------
# fold
# ---------------------------------------------------------------------------

class TestFold:
    def test_fold_some_calls_when_some(self):
        result = fold(some(5), lambda: "empty", lambda x: f"value: {x}")
        assert result == "value: 5"

    def test_fold_nothing_calls_when_nothing(self):
        result = fold(nothing(), lambda: "empty", lambda x: f"value: {x}")
        assert result == "empty"

    def test_fold_side_effect_tracking(self):
        calls = []
        fold(some(42),
             lambda: calls.append("nothing"),
             lambda x: calls.append(f"some:{x}"))
        assert calls == ["some:42"]

    def test_fold_nothing_side_effect(self):
        calls = []
        fold(nothing(),
             lambda: calls.append("nothing"),
             lambda x: calls.append(f"some:{x}"))
        assert calls == ["nothing"]

    def test_fold_returns_transformed_value(self):
        result = fold(some(10), lambda: 0, lambda x: x * x)
        assert result == 100

    def test_fold_nothing_returns_default_value(self):
        result = fold(nothing(), lambda: -1, lambda x: x * x)
        assert result == -1


# ---------------------------------------------------------------------------
# equals
# ---------------------------------------------------------------------------

class TestEquals:
    def test_equals_same_some(self):
        assert equals(some(5), some(5)) is True

    def test_equals_different_some(self):
        assert equals(some(5), some(6)) is False

    def test_equals_two_nothings(self):
        assert equals(nothing(), nothing()) is True

    def test_equals_some_vs_nothing(self):
        assert equals(some(5), nothing()) is False

    def test_equals_nothing_vs_some(self):
        assert equals(nothing(), some(5)) is False

    def test_equals_custom_eq_fn(self):
        """Custom equality function for complex types"""
        # Compare by absolute value
        abs_eq = lambda a, b: abs(a) == abs(b)
        assert equals(some(-5), some(5), abs_eq) is True
        assert equals(some(-5), some(6), abs_eq) is False

    def test_equals_nested_options(self):
        """option<option<T>> equality"""
        a = some(some(42))
        b = some(some(42))
        # Default equality compares the Some objects
        assert equals(a, b) is True

    def test_equals_strings(self):
        assert equals(some("hello"), some("hello")) is True
        assert equals(some("hello"), some("world")) is False

    def test_equals_zero_values(self):
        """Falsy values should still be equal"""
        assert equals(some(0), some(0)) is True
        assert equals(some(""), some("")) is True
        assert equals(some(False), some(False)) is True


# ---------------------------------------------------------------------------
# from_nullable / to_nullable
# ---------------------------------------------------------------------------

class TestNullableConversions:
    def test_from_nullable_with_value(self):
        assert from_nullable(42) == some(42)

    def test_from_nullable_with_none(self):
        assert is_nothing(from_nullable(None))

    def test_from_nullable_with_zero(self):
        """Zero is a valid value, not None"""
        assert from_nullable(0) == some(0)

    def test_from_nullable_with_empty_string(self):
        """Empty string is a valid value"""
        assert from_nullable("") == some("")

    def test_from_nullable_with_false(self):
        """False is a valid value"""
        assert from_nullable(False) == some(False)

    def test_to_nullable_some(self):
        assert to_nullable(some(42)) == 42

    def test_to_nullable_nothing(self):
        assert to_nullable(nothing()) is None

    def test_round_trip_some(self):
        assert to_nullable(from_nullable(42)) == 42

    def test_round_trip_none(self):
        assert to_nullable(from_nullable(None)) is None


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------

class TestImmutability:
    def test_map_does_not_mutate_input(self):
        opt = some([1, 2, 3])
        _ = map(opt, lambda lst: lst + [4])
        assert unwrap(opt) == [1, 2, 3]  # original unchanged

    def test_flat_map_does_not_mutate(self):
        opt = some(5)
        _ = flat_map(opt, lambda x: some(x * 2))
        assert unwrap(opt) == 5

    def test_filter_does_not_mutate(self):
        opt = some(5)
        _ = filter(opt, lambda x: x > 10)
        assert unwrap(opt) == 5


# ---------------------------------------------------------------------------
# Composition scenarios
# ---------------------------------------------------------------------------

class TestComposition:
    def test_map_then_filter(self):
        result = filter(map(some(3), lambda x: x * 2), lambda x: x > 5)
        assert result == some(6)

    def test_map_then_flat_map(self):
        double = lambda x: some(x * 2)
        result = flat_map(map(some(3), lambda x: x + 1), double)
        assert result == some(8)  # (3+1)*2 = 8

    def test_pipeline_with_nothing_short_circuit(self):
        result = some(0)
        result = filter(result, lambda x: x != 0)  # → Nothing
        result = map(result, lambda x: 100 // x)   # should not execute
        assert is_nothing(result)

    def test_real_world_safe_lookup(self):
        """Simulate safe dictionary lookup pattern"""
        users = {"alice": {"age": 30}, "bob": {"age": 25}}

        def lookup_user(name: str):
            return from_nullable(users.get(name))

        def get_age(user: dict):
            return from_nullable(user.get("age"))

        alice_age = flat_map(lookup_user("alice"), get_age)
        assert alice_age == some(30)

        missing_age = flat_map(lookup_user("carol"), get_age)
        assert is_nothing(missing_age)

    def test_fold_as_final_consumer(self):
        pipeline = map(some(10), lambda x: x * x)  # some(100)
        final = fold(pipeline, lambda: "no result", lambda x: f"result={x}")
        assert final == "result=100"

    def test_chaining_three_flat_maps(self):
        """Three-step monadic pipeline"""
        f = lambda x: some(x + 1)
        g = lambda x: some(x * 2)
        h = lambda x: some(x - 3)

        opt = some(5)
        result = flat_map(flat_map(flat_map(opt, f), g), h)
        # (5+1)*2-3 = 9
        assert result == some(9)


class TestProvedLaws:
    """Laws proved in Lean (option section of proofs/lean/Uncode/Level2.lean).

    The proofs are about a model. These tests hold this code to the same laws.
    """

    SAMPLES = [Some(5), Some(0), Some(-3), NOTHING]

    @staticmethod
    def half(x):
        return Some(x // 2) if x % 2 == 0 else NOTHING

    @staticmethod
    def pos(x):
        return Some(x) if x > 0 else NOTHING

    def test_map_identity_and_composition(self):
        for o in self.SAMPLES:
            assert map(o, lambda x: x) == o
            assert map(map(o, lambda x: x + 1), lambda x: x * 2) == map(o, lambda x: (x + 1) * 2)

    def test_the_monad_laws(self):
        for o in self.SAMPLES:
            assert flat_map(o, Some) == o
            assert flat_map(flat_map(o, self.half), self.pos) == flat_map(o, lambda x: flat_map(self.half(x), self.pos))
            assert map(o, lambda x: x + 1) == flat_map(o, lambda x: Some(x + 1))
        for x in (4, 3, 0):
            assert flat_map(Some(x), self.half) == self.half(x)

    def test_nothing_stays_nothing_and_no_function_is_called(self):
        calls = []
        assert map(NOTHING, calls.append) is NOTHING
        assert flat_map(NOTHING, calls.append) is NOTHING
        assert filter(NOTHING, calls.append) is NOTHING
        assert unwrap_or(NOTHING, 7) == 7
        assert calls == []

    def test_the_filter_laws(self):
        for o in self.SAMPLES:
            assert filter(o, lambda x: True) == o
            assert filter(o, lambda x: False) is NOTHING
            assert filter(filter(o, lambda x: x > -1), lambda x: x > -1) == filter(o, lambda x: x > -1)
            assert filter(filter(o, lambda x: x > -1), lambda x: x < 3) == filter(o, lambda x: -1 < x < 3)

    def test_fold_picks_the_case_and_loses_nothing(self):
        for o in self.SAMPLES:
            assert fold(o, lambda: NOTHING, Some) == o
            assert is_some(o) != is_none(o)

    def test_left_identity_needs_none_to_be_a_value(self):
        # Scenario S9 once said some(null) is nothing. That breaks this law.
        f = lambda v: Some("was None" if v is None else "was a value")
        assert flat_map(some(None), f) == f(None)
        assert is_some(some(None))

    def test_nullable_round_trip(self):
        for v in (1, 0, "", None):
            assert to_nullable(from_nullable(v)) == v
        assert from_nullable(to_nullable(some(None))) is NOTHING

    def test_an_option_always_equals_itself(self):
        o = Some(float("nan"))
        assert equals(o, o)
        assert equals(NOTHING, NOTHING)
        assert not equals(Some(1), NOTHING)

    def test_a_value_that_is_no_option_is_refused_not_treated_as_nothing(self):
        for call in (
            lambda: unwrap(42),
            lambda: unwrap_or(42, 0),
            lambda: is_some(42),
            lambda: is_none(None),
            lambda: map(42, lambda x: x),
            lambda: flat_map(42, Some),
            lambda: filter(42, lambda x: True),
            lambda: fold(42, lambda: 0, lambda v: v),
            lambda: equals(Some(1), 1),
            lambda: to_nullable(42),
        ):
            with pytest.raises(TypeError):
                call()


def test_nothing_is_a_no_and_some_is_a_yes_whatever_it_holds():
    """Until 29 Nov 2026 Nothing was truthy like any object, so `if cache.get(key):` read a miss as a
    hit. The same was changed for Err on 25 Nov 2026 at the owner's word (BUGS row 199)."""
    assert not NOTHING and not Nothing()
    assert some(0) and some(None) and some(False) and some("")
