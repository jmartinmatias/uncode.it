"""Tests for the `converge` Level-0 primitive."""

import importlib.util
import os

import pytest

_spec = importlib.util.spec_from_file_location(
    "converge_module",
    os.path.join(os.path.dirname(__file__), "__init__.py"),
)
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)

converge = _mod.converge


def test_s1_two_views_of_one_value():
    average = converge(lambda a, b: a / b, sum, len)
    assert average([2, 4, 6]) == 4


def test_s2_side_by_side_into_a_pair():
    assert converge(lambda a, b: (a, b), lambda x: x + 1, lambda x: x * 2)(5) == (6, 10)


def test_s3_s_form_with_identity():
    assert converge(lambda x, y: x + y, lambda x: x, lambda x: x * 10)(3) == 33


def test_s4_each_branch_runs_once():
    calls = {"f": 0, "g": 0}

    def f(x):
        calls["f"] += 1
        return x

    def g(x):
        calls["g"] += 1
        return x

    converge(lambda a, b: a + b, f, g)(1)
    assert calls == {"f": 1, "g": 1}


def test_s5_lazy():
    calls = []
    converge(lambda a, b: calls.append("c"), lambda x: calls.append("f"), lambda x: calls.append("g"))
    assert calls == []


def test_s6_errors_propagate():
    def boom(_):
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        converge(lambda a, b: a + b, lambda x: x, boom)(1)


@pytest.mark.parametrize("s", ["", "a", "hello"])
def test_law_compose_distributes(s):
    h = len
    c = lambda a, b: a * 100 + b  # noqa: E731
    f = lambda x: x + 1  # noqa: E731
    g = lambda x: x * 2  # noqa: E731
    left = converge(c, f, g)(h(s))
    right = converge(c, lambda t: f(h(t)), lambda t: g(h(t)))(s)
    assert left == right
