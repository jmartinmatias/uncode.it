"""
Tests for join (fan-in) primitive.
"""

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import join


class TestJoin:
    """Tests for join function."""

    def test_should_spread_values_to_joiner(self):
        """Should spread list values as positional arguments to joiner."""
        add = join(lambda a, b: a + b)
        assert add([3, 4]) == 7

    def test_should_work_with_single_value(self):
        """Should work with single-element input."""
        identity = join(lambda x: x)
        assert identity([42]) == 42

    def test_should_work_with_empty_input(self):
        """Should call joiner with no arguments for empty input."""
        no_args = join(lambda: "empty")
        assert no_args([]) == "empty"

    def test_should_preserve_value_order(self):
        """Should pass values to joiner in order."""
        ordered = join(lambda a, b, c: f"{a}-{b}-{c}")
        assert ordered([1, 2, 3]) == "1-2-3"

    def test_should_work_with_tuple_input(self):
        """Should work with tuple as well as list."""
        mul = join(lambda a, b: a * b)
        assert mul((3, 4)) == 12

    def test_should_propagate_joiner_exceptions(self):
        """Should re-raise exceptions from joiner."""
        def failing_joiner(a, b):
            raise ValueError("joiner error")

        j = join(failing_joiner)
        with pytest.raises(ValueError, match="joiner error"):
            j([1, 2])

    def test_should_work_with_mixed_types(self):
        """Should work with heterogeneous value types."""
        formatter = join(lambda name, age, active: f"{name}:{age}:{active}")
        result = formatter(["Alice", 30, True])
        assert result == "Alice:30:True"

    def test_should_be_composable_with_split_pattern(self):
        """Should naturally complement split fan-out pattern."""
        # Simulate split(double, triple)(5) = [10, 15]
        split_results = [10, 15]

        summer = join(lambda a, b: a + b)
        result = summer(split_results)
        assert result == 25

    def test_should_return_joiner_result_directly(self):
        """Should return exactly what joiner returns (no wrapping)."""
        as_dict = join(lambda a, b: {'first': a, 'second': b})
        result = as_dict([1, 2])
        assert result == {'first': 1, 'second': 2}

    def test_should_work_with_any_callable_joiner(self):
        """Should work with any callable, including built-ins."""
        lst_join = join(list)
        result = lst_join([[1, 2, 3]])
        assert result == [1, 2, 3]

        # Using max as joiner
        max_join = join(max)
        assert max_join([3, 7, 5]) == 7

    def test_should_be_pipeable(self):
        """Result should be a plain callable function."""
        j = join(lambda a, b: a + b)
        assert callable(j)
        assert j([1, 2]) == 3


class TestProvedRules:
    """Spec S11 to S13: the rules proved in Lean (23 Nov 2026)."""

    @pytest.mark.parametrize("not_a_list", ["xy", {"k1": 1, "k2": 2}, 5, {1, 2}])
    def test_s11_only_a_list_or_a_tuple_is_a_list_of_values(self, not_a_list):
        with pytest.raises(TypeError):
            join(lambda a, b: f"{a}|{b}")(not_a_list)

    def test_s11_a_tuple_is_accepted(self):
        assert join(lambda a, b: a + b)((10, 20)) == 30

    def test_s12_a_wrong_number_of_values_is_refused(self):
        with pytest.raises(TypeError):
            join(lambda a, b: a + b)([10])
        with pytest.raises(TypeError):
            join(lambda a, b: a + b)([1, 2, 3])

    def test_s13_joining_with_give_the_list_back_is_the_split(self):
        fns = [lambda x: x + 1, lambda x: x * 3, lambda x: x - 2]
        results = [f(5) for f in fns]
        assert join(lambda *vs: list(vs))(results) == results
