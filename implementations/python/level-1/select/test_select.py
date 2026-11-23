"""Tests for the `select` Level-1 primitive."""

import importlib.util
import os
import sys

import pytest

# `select` shadows Python's stdlib select module, so we must register the
# module in sys.modules before exec to satisfy dataclass introspection.
_spec = importlib.util.spec_from_file_location(
    "select_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
sys.modules["select_module"] = _mod
_spec.loader.exec_module(_mod)

select = _mod.select
select_async = _mod.select_async
SelectCase = _mod.SelectCase
select_value = _mod.select_value
select_type = _mod.select_type


# ---------------------------------------------------------------------------
# select — pattern matching
# ---------------------------------------------------------------------------

def test_should_return_callable():
    fn = select([])
    assert callable(fn)


def test_should_match_first_case():
    fn = select([
        SelectCase(when=lambda x: x > 0, then=lambda x: "positive"),
        SelectCase(when=lambda x: x < 0, then=lambda x: "negative"),
    ])
    assert fn(5) == "positive"


def test_should_match_second_case():
    fn = select([
        SelectCase(when=lambda x: x > 10, then=lambda x: "big"),
        SelectCase(when=lambda x: x > 0, then=lambda x: "small"),
    ])
    assert fn(5) == "small"


def test_should_short_circuit_on_first_match():
    called = []
    fn = select([
        SelectCase(when=lambda x: True, then=lambda x: "first"),
        SelectCase(when=lambda x: (called.append(x), True)[1], then=lambda x: "second"),
    ])
    fn(1)
    assert called == [], "second case should not have been evaluated"


def test_should_return_none_when_no_match_and_no_default():
    fn = select([
        SelectCase(when=lambda x: x > 100, then=lambda x: "big"),
    ])
    assert fn(5) is None


def test_should_use_default_when_no_match():
    fn = select(
        [SelectCase(when=lambda x: x > 100, then=lambda x: "big")],
        default_case=lambda x: "default",
    )
    assert fn(5) == "default"


def test_should_accept_dict_form():
    fn = select([
        {"when": lambda x: x > 0, "then": lambda x: x * 2},
    ])
    assert fn(5) == 10


def test_should_pass_input_to_then_handler():
    fn = select([
        SelectCase(when=lambda x: True, then=lambda x: x * 3),
    ])
    assert fn(7) == 21


def test_should_return_none_for_empty_cases():
    fn = select([])
    assert fn(42) is None


def test_should_return_default_for_empty_cases():
    fn = select([], default_case=lambda x: "fallback")
    assert fn(42) == "fallback"


# ---------------------------------------------------------------------------
# select_value — convenience
# ---------------------------------------------------------------------------

def test_select_value_should_match_by_equality():
    fn = select_value({
        "red": lambda x: "#ff0000",
        "green": lambda x: "#00ff00",
    })
    assert fn("red") == "#ff0000"
    assert fn("green") == "#00ff00"


def test_select_value_should_return_none_for_no_match():
    fn = select_value({"a": lambda x: 1})
    assert fn("b") is None


def test_select_value_should_use_default():
    fn = select_value(
        {"a": lambda x: 1},
        default_case=lambda x: -1,
    )
    assert fn("b") == -1


# ---------------------------------------------------------------------------
# select_type — convenience
# ---------------------------------------------------------------------------

def test_select_type_should_match_by_type():
    fn = select_type({
        int: lambda x: f"int:{x}",
        str: lambda x: f"str:{x}",
    })
    assert fn(42) == "int:42"
    assert fn("hello") == "str:hello"


def test_select_type_should_return_none_for_no_match():
    fn = select_type({int: lambda x: x})
    assert fn("hello") is None


# ---------------------------------------------------------------------------
# select_async
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_select_async_should_match_first_case():
    fn = select_async([
        SelectCase(when=lambda x: x > 0, then=lambda x: "positive"),
    ])
    assert await fn(5) == "positive"


@pytest.mark.asyncio
async def test_select_async_should_use_default():
    fn = select_async(
        [SelectCase(when=lambda x: x > 100, then=lambda x: "big")],
        default_case=lambda x: "default",
    )
    assert await fn(5) == "default"


@pytest.mark.asyncio
async def test_select_async_should_return_none_for_no_match():
    fn = select_async([
        SelectCase(when=lambda x: x > 100, then=lambda x: "big"),
    ])
    assert await fn(5) is None


class TestProvedRules:
    """Spec S11 to S13: the rules proved in Lean (23 Nov 2026)."""

    def test_s11_after_the_first_match_no_later_test_is_looked_at(self):
        calls = [0, 0, 0]
        defaulted = []

        def case(i, hit):
            def when(x):
                calls[i] += 1
                return hit
            return {"when": when, "then": lambda x: f"case{i}"}

        result = select([case(0, True), case(1, True), case(2, False)], lambda x: defaulted.append(1) or "default")(1)
        assert result == "case0" and calls == [1, 0, 0] and not defaulted

    def test_s12_two_lists_of_cases_one_after_the_other(self):
        a = [{"when": lambda x: x < 0, "then": lambda x: "negative"}]
        b = [{"when": lambda x: x > 100, "then": lambda x: "big"}]
        default = lambda x: "other"  # noqa: E731
        for x in (-5, 500, 7):
            first = select(a)(x)
            assert select(a + b, default)(x) == (first if first is not None else select(b, default)(x))

    def test_s13_a_plain_function_returning_a_coroutine_is_awaited(self):
        import asyncio

        async def no(x):
            return False

        async def yes(x):
            return True

        async def second(x):
            return "second"

        cases = [
            {"when": lambda x: no(x), "then": lambda x: "first"},
            {"when": lambda x: yes(x), "then": lambda x: second(x)},
        ]
        assert asyncio.run(select_async(cases)(1)) == "second"
