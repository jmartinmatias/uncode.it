"""
Comprehensive test suite for the result primitive.

Tests all spec-defined behaviors, laws, and edge cases.
30+ scenarios covering Ok, Err, all operations, and monad laws.
"""

import pytest
import json
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    Ok,
    Err,
    ok,
    err,
    is_ok,
    is_err,
    unwrap,
    unwrap_or,
    unwrap_err,
    map,
    map_err,
    flat_map,
    and_then,
    flat_map_err,
    or_else,
    fold,
    try_catch,
    all_ok,
    equals,
)


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------

class TestConstruction:
    def test_ok_wraps_integer(self):
        r = ok(42)
        assert isinstance(r, Ok)
        assert r.value == 42

    def test_ok_wraps_string(self):
        r = ok("hello")
        assert isinstance(r, Ok)
        assert r.value == "hello"

    def test_ok_wraps_none(self):
        r = ok(None)
        assert isinstance(r, Ok)
        assert r.value is None

    def test_ok_wraps_dict(self):
        data = {"name": "alice", "age": 30}
        r = ok(data)
        assert isinstance(r, Ok)
        assert r.value == data

    def test_ok_wraps_list(self):
        r = ok([1, 2, 3])
        assert isinstance(r, Ok)
        assert r.value == [1, 2, 3]

    def test_err_wraps_string(self):
        r = err("user not found")
        assert isinstance(r, Err)
        assert r.error == "user not found"

    def test_err_wraps_exception(self):
        e = ValueError("bad input")
        r = err(e)
        assert isinstance(r, Err)
        assert r.error is e

    def test_err_wraps_custom_type(self):
        from dataclasses import dataclass
        @dataclass
        class AppError:
            code: str
            message: str
        error_val = AppError("NOT_FOUND", "Resource not found")
        r = err(error_val)
        assert isinstance(r, Err)
        assert r.error == error_val

    def test_ok_is_immutable(self):
        r = ok(42)
        with pytest.raises((AttributeError, TypeError)):
            r.value = 99  # type: ignore

    def test_err_is_immutable(self):
        r = err("failed")
        with pytest.raises((AttributeError, TypeError)):
            r.error = "other"  # type: ignore


# ---------------------------------------------------------------------------
# is_ok / is_err
# ---------------------------------------------------------------------------

class TestPredicates:
    @pytest.mark.parametrize("value", [0, "", False, None, [], {}, 42, "hello"])
    def test_is_ok_true_for_any_ok_value(self, value):
        assert is_ok(ok(value)) is True

    def test_is_ok_false_for_err(self):
        assert is_ok(err("failed")) is False

    def test_is_err_true_for_err(self):
        assert is_err(err("failed")) is True

    @pytest.mark.parametrize("value", [0, "", False, None, [], {}, 42])
    def test_is_err_false_for_ok(self, value):
        assert is_err(ok(value)) is False


# ---------------------------------------------------------------------------
# unwrap / unwrap_or / unwrap_err
# ---------------------------------------------------------------------------

class TestUnwrap:
    def test_unwrap_ok_returns_value(self):
        assert unwrap(ok(42)) == 42

    def test_unwrap_ok_string(self):
        assert unwrap(ok("hello")) == "hello"

    def test_unwrap_err_raises(self):
        with pytest.raises(ValueError):
            unwrap(err("failed"))

    def test_unwrap_err_message_in_exception(self):
        with pytest.raises(ValueError, match="user not found"):
            unwrap(err("user not found"))

    def test_unwrap_or_ok_returns_value(self):
        assert unwrap_or(ok(42), 0) == 42

    def test_unwrap_or_err_returns_default(self):
        assert unwrap_or(err("failed"), 0) == 0

    def test_unwrap_or_ignores_default_when_ok(self):
        assert unwrap_or(ok("real"), "default") == "real"

    def test_unwrap_or_zero_not_confused(self):
        assert unwrap_or(ok(0), 99) == 0

    def test_unwrap_or_false_not_confused(self):
        assert unwrap_or(ok(False), True) is False

    def test_unwrap_err_returns_error(self):
        assert unwrap_err(err("failed")) == "failed"

    def test_unwrap_err_on_ok_raises(self):
        with pytest.raises(ValueError, match="unwrapErr on Ok"):
            unwrap_err(ok(42))

    def test_unwrap_err_exception_type(self):
        e = RuntimeError("boom")
        assert unwrap_err(err(e)) is e


# ---------------------------------------------------------------------------
# map
# ---------------------------------------------------------------------------

class TestMap:
    def test_map_ok_applies_function(self):
        result = map(ok(5), lambda x: x * 2)
        assert result == ok(10)

    def test_map_err_passes_through(self):
        result = map(err("failed"), lambda x: x * 2)
        assert result == err("failed")

    def test_map_identity_law(self):
        """map(res, identity) === res"""
        r = ok(42)
        assert map(r, lambda x: x) == r

    def test_map_identity_err(self):
        r = err("oops")
        assert map(r, lambda x: x) == r

    def test_map_composition_law(self):
        """map(map(res, f), g) === map(res, compose(g, f))"""
        r = ok(3)
        double = lambda x: x * 2
        add_one = lambda x: x + 1
        chained = map(map(r, double), add_one)
        composed = map(r, lambda x: add_one(double(x)))
        assert chained == composed

    def test_map_string_transform(self):
        result = map(ok("hello"), str.upper)
        assert result == ok("HELLO")

    def test_map_does_not_affect_err(self):
        original_error = "original error"
        result = map(err(original_error), lambda x: x * 1000)
        assert unwrap_err(result) == original_error

    def test_map_chain_multiple(self):
        r = ok(2)
        result = map(map(map(r, lambda x: x + 1), lambda x: x * 3), lambda x: x - 2)
        assert result == ok(7)  # (2+1)*3-2 = 7


# ---------------------------------------------------------------------------
# map_err
# ---------------------------------------------------------------------------

class TestMapErr:
    def test_map_err_err_applies_function(self):
        result = map_err(err("failed"), lambda e: f"Error: {e}")
        assert result == err("Error: failed")

    def test_map_err_ok_passes_through(self):
        result = map_err(ok(5), lambda e: f"Error: {e}")
        assert result == ok(5)

    def test_map_err_chain(self):
        result = map_err(
            map_err(err("not_found"), lambda e: e.upper()),
            lambda e: f"[{e}]"
        )
        assert result == err("[NOT_FOUND]")

    def test_map_err_type_transformation(self):
        result = map_err(err("404"), int)
        assert result == err(404)


# ---------------------------------------------------------------------------
# flat_map / and_then
# ---------------------------------------------------------------------------

class TestFlatMap:
    def test_flat_map_ok_returns_fn_result(self):
        result = flat_map(ok(5), lambda x: ok(x * 2))
        assert result == ok(10)

    def test_flat_map_ok_fn_returns_err(self):
        result = flat_map(ok(5), lambda x: err("too big"))
        assert result == err("too big")

    def test_flat_map_err_passes_through(self):
        result = flat_map(err("failed"), lambda x: ok(x))
        assert result == err("failed")

    def test_flat_map_right_identity_law(self):
        """flatMap(res, ok) === res"""
        r = ok(42)
        assert flat_map(r, ok) == r

    def test_flat_map_left_identity_law(self):
        """flatMap(ok(x), f) === f(x)"""
        x = 5
        f = lambda v: ok(v * 2)
        assert flat_map(ok(x), f) == f(x)

    def test_flat_map_associativity_law(self):
        """flatMap(flatMap(res, f), g) === flatMap(res, x => flatMap(f(x), g))"""
        r = ok(3)
        f = lambda x: ok(x * 2)
        g = lambda x: ok(x + 1)
        left = flat_map(flat_map(r, f), g)
        right = flat_map(r, lambda x: flat_map(f(x), g))
        assert left == right

    def test_and_then_is_alias(self):
        """and_then is alias for flat_map"""
        r = ok(10)
        assert and_then(r, lambda x: ok(x + 5)) == flat_map(r, lambda x: ok(x + 5))

    def test_flat_map_chain(self):
        """Multi-step pipeline"""
        parse = lambda s: try_catch(lambda: int(s))
        double = lambda n: ok(n * 2)
        to_str = lambda n: ok(str(n))

        result = flat_map(flat_map(flat_map(ok("21"), parse), double), to_str)
        assert result == ok("42")

    def test_flat_map_chain_short_circuits_on_err(self):
        """Error propagates through chain without calling subsequent fns"""
        calls = []

        def track(label):
            def fn(x):
                calls.append(label)
                return ok(x)
            return fn

        result = flat_map(
            flat_map(
                flat_map(ok(1), track("step1")),
                lambda _: err("boom")
            ),
            track("step2")
        )
        assert is_err(result)
        assert "step2" not in calls


# ---------------------------------------------------------------------------
# flat_map_err / or_else
# ---------------------------------------------------------------------------

class TestFlatMapErr:
    def test_flat_map_err_recovers_from_err(self):
        result = flat_map_err(err("not found"), lambda e: ok("default"))
        assert result == ok("default")

    def test_flat_map_err_ok_passes_through(self):
        result = flat_map_err(ok(5), lambda e: ok(0))
        assert result == ok(5)

    def test_flat_map_err_can_return_different_err(self):
        result = flat_map_err(err("original"), lambda e: err(f"wrapped: {e}"))
        assert result == err("wrapped: original")

    def test_or_else_alias(self):
        result = or_else(err("x"), lambda e: ok(42))
        assert result == ok(42)
        result2 = or_else(ok(5), lambda e: ok(0))
        assert result2 == ok(5)


# ---------------------------------------------------------------------------
# fold
# ---------------------------------------------------------------------------

class TestFold:
    def test_fold_ok_calls_when_ok(self):
        result = fold(ok(5), lambda e: "error", lambda x: f"success: {x}")
        assert result == "success: 5"

    def test_fold_err_calls_when_err(self):
        result = fold(err("failed"), lambda e: f"error: {e}", lambda x: "ok")
        assert result == "error: failed"

    def test_fold_side_effect_tracking(self):
        calls = []
        fold(ok(42),
             lambda e: calls.append(f"err:{e}"),
             lambda x: calls.append(f"ok:{x}"))
        assert calls == ["ok:42"]

    def test_fold_err_side_effect(self):
        calls = []
        fold(err("oops"),
             lambda e: calls.append(f"err:{e}"),
             lambda x: calls.append(f"ok:{x}"))
        assert calls == ["err:oops"]

    def test_fold_returns_computed_value(self):
        result = fold(ok(10), lambda e: -1, lambda x: x * x)
        assert result == 100

    def test_fold_err_returns_default(self):
        result = fold(err("nope"), lambda e: -1, lambda x: x * x)
        assert result == -1


# ---------------------------------------------------------------------------
# try_catch
# ---------------------------------------------------------------------------

class TestTryCatch:
    def test_try_catch_success(self):
        result = try_catch(lambda: json.loads('{"key": "value"}'))
        assert is_ok(result)
        assert unwrap(result) == {"key": "value"}

    def test_try_catch_exception(self):
        result = try_catch(lambda: json.loads("invalid json"))
        assert is_err(result)
        assert isinstance(unwrap_err(result), Exception)

    def test_try_catch_zero_division(self):
        result = try_catch(lambda: 1 // 0)
        assert is_err(result)
        assert isinstance(unwrap_err(result), ZeroDivisionError)

    def test_try_catch_value_error(self):
        result = try_catch(lambda: int("not a number"))
        assert is_err(result)
        assert isinstance(unwrap_err(result), ValueError)

    def test_try_catch_success_with_simple_computation(self):
        result = try_catch(lambda: 2 + 2)
        assert result == ok(4)


# ---------------------------------------------------------------------------
# all_ok
# ---------------------------------------------------------------------------

class TestAllOk:
    def test_all_ok_all_success(self):
        result = all_ok([ok(1), ok(2), ok(3)])
        assert result == ok([1, 2, 3])

    def test_all_ok_with_err(self):
        result = all_ok([ok(1), err("b"), ok(3)])
        assert result == err("b")

    def test_all_ok_first_err_wins(self):
        result = all_ok([err("first"), err("second"), ok(3)])
        assert result == err("first")

    def test_all_ok_empty_list(self):
        result = all_ok([])
        assert result == ok([])

    def test_all_ok_single_ok(self):
        result = all_ok([ok(42)])
        assert result == ok([42])

    def test_all_ok_single_err(self):
        result = all_ok([err("only")])
        assert result == err("only")

    def test_all_ok_preserves_order(self):
        result = all_ok([ok(3), ok(1), ok(2)])
        assert result == ok([3, 1, 2])


# ---------------------------------------------------------------------------
# equals
# ---------------------------------------------------------------------------

class TestEquals:
    def test_equals_same_ok(self):
        assert equals(ok(5), ok(5)) is True

    def test_equals_different_ok(self):
        assert equals(ok(5), ok(6)) is False

    def test_equals_same_err(self):
        assert equals(err("a"), err("a")) is True

    def test_equals_different_err(self):
        assert equals(err("a"), err("b")) is False

    def test_equals_ok_vs_err(self):
        assert equals(ok(5), err("a")) is False

    def test_equals_err_vs_ok(self):
        assert equals(err("a"), ok(5)) is False

    def test_equals_custom_eq_fn(self):
        abs_eq = lambda a, b: abs(a) == abs(b)
        assert equals(ok(-5), ok(5), abs_eq) is True
        assert equals(ok(-5), ok(6), abs_eq) is False

    def test_equals_zero_values(self):
        assert equals(ok(0), ok(0)) is True
        assert equals(ok(""), ok("")) is True


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------

class TestImmutability:
    def test_map_does_not_mutate(self):
        r = ok(5)
        _ = map(r, lambda x: x * 2)
        assert unwrap(r) == 5

    def test_flat_map_does_not_mutate(self):
        r = ok(5)
        _ = flat_map(r, lambda x: ok(x * 2))
        assert unwrap(r) == 5

    def test_map_err_does_not_mutate(self):
        r = err("original")
        _ = map_err(r, lambda e: "modified")
        assert unwrap_err(r) == "original"


# ---------------------------------------------------------------------------
# Composition scenarios
# ---------------------------------------------------------------------------

class TestComposition:
    def test_map_then_flat_map(self):
        result = flat_map(map(ok(3), lambda x: x + 1), lambda x: ok(x * 2))
        assert result == ok(8)  # (3+1)*2 = 8

    def test_or_else_recovery_pipeline(self):
        """Demonstrate fallback pattern"""
        primary = lambda: err("primary failed")
        backup = lambda e: ok("backup value")

        result = or_else(primary(), backup)
        assert result == ok("backup value")

    def test_real_world_parse_and_validate(self):
        """Parse integer, validate range, transform"""
        def parse_int(s: str):
            return try_catch(lambda: int(s))

        def validate_positive(n: int):
            return ok(n) if n > 0 else err(f"{n} is not positive")

        def double(n: int):
            return ok(n * 2)

        pipeline = lambda s: flat_map(flat_map(parse_int(s), validate_positive), double)

        assert pipeline("5") == ok(10)
        assert pipeline("-3") == err("-3 is not positive")
        assert is_err(pipeline("abc"))

    def test_all_ok_combines_results(self):
        """Validate multiple values"""
        validate_positive = lambda n: ok(n) if n > 0 else err(f"{n} not positive")
        results = [validate_positive(x) for x in [1, 2, 3]]
        assert all_ok(results) == ok([1, 2, 3])

        mixed = [validate_positive(x) for x in [1, -2, 3]]
        assert all_ok(mixed) == err("-2 not positive")

    def test_map_err_then_or_else(self):
        """Error transformation then recovery"""
        result = or_else(
            map_err(err("raw error"), lambda e: f"FORMATTED: {e}"),
            lambda e: ok(f"recovered from: {e}")
        )
        assert result == ok("recovered from: FORMATTED: raw error")

    def test_fold_as_final_consumer(self):
        pipeline = map(ok(10), lambda x: x * x)  # ok(100)
        final = fold(pipeline, lambda e: f"error: {e}", lambda x: f"result={x}")
        assert final == "result=100"


class _R:
    """The functions imported at the top of this file, under one name."""

    map = staticmethod(map)
    map_err = staticmethod(map_err)
    flat_map = staticmethod(flat_map)
    or_else = staticmethod(or_else)
    fold = staticmethod(fold)
    unwrap = staticmethod(unwrap)
    unwrap_or = staticmethod(unwrap_or)
    unwrap_err = staticmethod(unwrap_err)
    is_ok = staticmethod(is_ok)
    is_err = staticmethod(is_err)
    all_ok = staticmethod(all_ok)
    equals = staticmethod(equals)


class TestProvedLaws:
    """Laws proved in Lean (result section of proofs/lean/Uncode/Level2.lean)."""

    SAMPLES = [Ok(5), Ok(0), Ok(-3), Err("boom"), Err("")]

    @staticmethod
    def half(x):
        return Ok(x // 2) if x % 2 == 0 else Err("odd")

    @staticmethod
    def pos(x):
        return Ok(x) if x > 0 else Err("not positive")

    def test_map_identity_and_composition(self):
        R = _R

        for r in self.SAMPLES:
            assert R.map(r, lambda x: x) == r
            assert R.map(R.map(r, lambda x: x + 1), lambda x: x * 2) == R.map(r, lambda x: (x + 1) * 2)

    def test_the_monad_laws(self):
        R = _R

        for r in self.SAMPLES:
            assert R.flat_map(r, Ok) == r
            assert R.flat_map(R.flat_map(r, self.half), self.pos) == R.flat_map(r, lambda x: R.flat_map(self.half(x), self.pos))
        for x in (4, 3, 0):
            assert R.flat_map(Ok(x), self.half) == self.half(x)

    def test_an_error_passes_through_and_nothing_after_it_is_called(self):
        R = _R

        calls = []
        e = Err("boom")
        assert R.map(e, calls.append) is e
        assert R.flat_map(e, calls.append) is e
        assert R.unwrap_or(e, 0) == 0
        assert calls == []

    def test_map_err_and_or_else_mirror_map_and_flat_map(self):
        R = _R

        for r in self.SAMPLES:
            assert R.map_err(r, lambda e: e) == r
            assert R.map_err(R.map_err(r, lambda e: e + "!"), len) == R.map_err(r, lambda e: len(e + "!"))
            assert R.or_else(r, Err) == r
            assert R.map(R.map_err(r, lambda e: e + "!"), lambda x: x + 1) == R.map_err(R.map(r, lambda x: x + 1), lambda e: e + "!")

    def test_fold_picks_the_case_and_loses_nothing(self):
        R = _R

        for r in self.SAMPLES:
            assert R.fold(r, Err, Ok) == r
            assert R.is_ok(r) != R.is_err(r)

    def test_all_is_every_value_in_order_or_the_first_error(self):
        R = _R

        for vs in ([], [1], [1, 2, 3]):
            assert R.all_ok([Ok(v) for v in vs]) == Ok(vs)
        assert R.all_ok([Ok(1), Err("a"), Ok(3), Err("b")]) == Err("a")

    def test_a_result_always_equals_itself(self):
        R = _R

        nan = float("nan")
        r, e = Ok(nan), Err(nan)
        assert R.equals(r, r) and R.equals(e, e)
        assert not R.equals(Ok(1), Err(1))
        assert R.equals(Err({"code": 1, "at": 5}), Err({"code": 1, "at": 9}), None, lambda a, b: a["code"] == b["code"])

    def test_unwrap_raises_the_original_exception_unchanged(self):
        R = _R

        original = KeyError("id")
        with pytest.raises(KeyError) as caught:
            R.unwrap(Err(original))
        assert caught.value is original
        with pytest.raises(ValueError, match="404") as other:
            R.unwrap(Err({"code": 404}))
        assert other.value.error == {"code": 404}

    def test_a_value_that_is_no_result_is_refused_not_treated_as_an_error(self):
        R = _R

        for call in (
            lambda: R.unwrap(42),
            lambda: R.unwrap_or(42, 0),
            lambda: R.unwrap_err(42),
            lambda: R.is_ok(42),
            lambda: R.is_err(None),
            lambda: R.map(42, lambda x: x),
            lambda: R.map_err(42, lambda x: x),
            lambda: R.flat_map(42, Ok),
            lambda: R.or_else(42, Err),
            lambda: R.fold(42, lambda e: e, lambda v: v),
            lambda: R.all_ok([Ok(1), 42]),
            lambda: R.equals(Ok(1), 1),
        ):
            with pytest.raises(TypeError):
                call()
