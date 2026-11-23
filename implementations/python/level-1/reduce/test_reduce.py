"""
Tests for reduce primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    reduce, reduce_async,
    sum_reducer, count_reducer, group_by_reducer
)


class TestReduce:
    """Tests for reduce function."""

    def test_should_accumulate_with_initial_value(self):
        """Should accumulate collection with provided initial value."""
        summer = reduce(lambda acc, x, i: acc + x, 0)
        assert summer([1, 2, 3, 4, 5]) == 15

    def test_should_use_first_element_as_initial_when_none_provided(self):
        """Should use first element as initial when no initial_value given."""
        product = reduce(lambda acc, x, i: acc * x)
        assert product([2, 3, 4]) == 24

    def test_should_return_single_element_without_calling_reducer(self):
        """Should return single element directly when no initial_value."""
        called = []
        def tracking_reducer(acc, x, i):
            called.append((acc, x, i))
            return acc + x

        r = reduce(tracking_reducer)
        result = r([42])

        assert result == 42
        assert called == []  # Reducer never called

    def test_should_raise_type_error_for_empty_collection_without_initial(self):
        """Should raise TypeError when empty collection and no initial value."""
        r = reduce(lambda acc, x, i: acc + x)
        with pytest.raises(TypeError):
            r([])

    def test_should_handle_empty_collection_with_initial_value(self):
        """Should return initial value for empty collection."""
        r = reduce(lambda acc, x, i: acc + x, 100)
        assert r([]) == 100

    def test_should_pass_index_to_reducer(self):
        """Should pass correct index (not reset) to reducer."""
        indices = []
        def capture_index(acc, x, i):
            indices.append(i)
            return acc

        r = reduce(capture_index, None)
        r([10, 20, 30])
        assert indices == [0, 1, 2]

    def test_should_pass_index_starting_at_1_when_no_initial(self):
        """When no initial value, index of first reducer call is 1."""
        indices = []
        def capture_index(acc, x, i):
            indices.append(i)
            return acc

        r = reduce(capture_index)
        r([10, 20, 30])
        # First element (index 0) becomes acc, reducer starts at index 1
        assert indices == [1, 2]

    def test_should_not_mutate_original_collection(self):
        """Should not mutate the original input collection."""
        original = [1, 2, 3, 4, 5]
        r = reduce(lambda acc, x, i: acc + x, 0)
        r(original)
        assert original == [1, 2, 3, 4, 5]

    def test_should_build_string_via_reduce(self):
        """Should concatenate strings through reduce."""
        concat = reduce(lambda acc, s, i: acc + s, "")
        result = concat(["hello", " ", "world"])
        assert result == "hello world"

    def test_should_flatten_nested_lists(self):
        """Should flatten a list of lists via reduce."""
        flatten = reduce(lambda acc, lst, i: acc + lst, [])
        result = flatten([[1, 2], [3, 4], [5]])
        assert result == [1, 2, 3, 4, 5]

    def test_should_find_maximum(self):
        """Should find maximum value via reduce."""
        find_max = reduce(lambda acc, x, i: x if x > acc else acc)
        assert find_max([3, 1, 4, 1, 5, 9, 2, 6]) == 9

    def test_should_count_occurrences(self):
        """Should count occurrences of a value."""
        count_fives = reduce(lambda acc, x, i: acc + (1 if x == 5 else 0), 0)
        assert count_fives([1, 5, 3, 5, 5, 2]) == 3

    @pytest.mark.parametrize("collection,expected", [
        ([1, 2, 3], 6),
        ([10], 10),
        ([], 0),
        ([100, -50, 25], 75),
    ])
    def test_sum_with_various_collections(self, collection, expected):
        """Should sum various collections correctly."""
        summer = reduce(lambda acc, x, i: acc + x, 0)
        assert summer(collection) == expected

    def test_should_work_with_generator_input(self):
        """Should work with generator inputs."""
        r = reduce(lambda acc, x, i: acc + x, 0)
        result = r(x * 2 for x in range(1, 4))
        assert result == 12  # 2 + 4 + 6

    def test_should_accumulate_into_dict(self):
        """Should accumulate elements into a dictionary."""
        pairs = [("a", 1), ("b", 2), ("c", 3)]
        to_dict = reduce(lambda acc, pair, i: {**acc, pair[0]: pair[1]}, {})
        result = to_dict(pairs)
        assert result == {"a": 1, "b": 2, "c": 3}


class TestReduceAsync:
    """Tests for reduce_async function."""

    @pytest.mark.asyncio
    async def test_should_reduce_with_async_reducer(self):
        """Should accumulate with async reducer function."""
        async def async_sum(acc, x, i):
            await asyncio.sleep(0.001)
            return acc + x

        r = reduce_async(async_sum, 0)
        result = await r([1, 2, 3, 4, 5])
        assert result == 15

    @pytest.mark.asyncio
    async def test_should_support_sync_reducer_in_async_context(self):
        """Should work with sync reducer in async context."""
        r = reduce_async(lambda acc, x, i: acc * x, 1)
        result = await r([2, 3, 4])
        assert result == 24

    @pytest.mark.asyncio
    async def test_should_raise_for_empty_with_no_initial(self):
        """Should raise TypeError for empty collection with no initial value."""
        r = reduce_async(lambda acc, x, i: acc + x)
        with pytest.raises(TypeError):
            await r([])

    @pytest.mark.asyncio
    async def test_should_execute_sequentially(self):
        """Should execute async reducer sequentially (order preserved)."""
        order = []

        async def ordered_reducer(acc, x, i):
            order.append(x)
            return acc + x

        r = reduce_async(ordered_reducer, 0)
        await r([1, 2, 3])
        assert order == [1, 2, 3]


class TestConvenienceReducers:
    """Tests for convenience reducer factories."""

    def test_sum_reducer_should_sum_numbers(self):
        """sum_reducer should sum numeric elements."""
        r = sum_reducer()
        assert r([1, 2, 3, 4, 5]) == 15

    def test_sum_reducer_with_custom_initial(self):
        """sum_reducer with custom initial value."""
        r = sum_reducer(initial=100)
        assert r([1, 2, 3]) == 106

    def test_count_reducer_should_count_all_elements(self):
        """count_reducer should count elements regardless of value."""
        r = count_reducer()
        assert r([10, 20, 30, 40]) == 4
        assert r([]) == 0
        assert r([None, False, 0, ""]) == 4

    def test_group_by_reducer_should_group_elements(self):
        """group_by_reducer should group elements by key function."""
        group_by_parity = group_by_reducer(lambda x: 'even' if x % 2 == 0 else 'odd')
        result = group_by_parity([1, 2, 3, 4, 5])
        assert result == {'odd': [1, 3, 5], 'even': [2, 4]}

    def test_group_by_reducer_with_string_keys(self):
        """group_by_reducer should work with string categorization."""
        words = ["apple", "ant", "banana", "bear", "cherry"]
        by_first_letter = group_by_reducer(lambda w: w[0])
        result = by_first_letter(words)
        assert result == {'a': ['apple', 'ant'], 'b': ['banana', 'bear'], 'c': ['cherry']}


class TestProvedRules:
    """Spec S13 to S15: the rules proved in Lean (23 Nov 2026)."""

    def test_s13_an_ordinary_two_argument_reducer_works(self):
        import operator
        assert reduce(lambda acc, x: acc + x, 0)([1, 2, 3]) == 6
        assert reduce(operator.add, 0)([1, 2, 3]) == 6
        assert reduce(min)([3, 9, 4]) == 3
        assert reduce(max)([3, 9, 4]) == 9
        assert reduce(lambda acc, x, scale=1: acc + x * scale, 0)([1, 2, 3]) == 6

    def test_s13_a_reducer_that_requires_the_index_gets_it(self):
        assert reduce(lambda acc, x, i: acc + [i], [])(["a", "b"]) == [0, 1]

    def test_s14_an_explicit_none_start_value_is_a_start_value(self):
        assert reduce(lambda acc, x: (100 if acc is None else acc) + x, None)([1, 2]) == 103

    def test_s15_a_plain_function_returning_a_coroutine_is_awaited(self):
        async def add(acc, x):
            return acc + x

        assert asyncio.run(reduce_async(lambda acc, x: add(acc, x), 0)([1, 2, 3])) == 6
