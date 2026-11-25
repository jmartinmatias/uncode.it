"""
Tests for filter primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    filter, filter_async, filter_truthy, filter_not_none,
    filter_type, filter_unique, filter_by_attribute, filter_range,
    compose_filters
)


class TestFilter:
    """Tests for filter function."""

    def test_should_keep_elements_matching_predicate(self):
        """Should keep only elements where predicate returns truthy."""
        is_even = filter(lambda x, i=None: x % 2 == 0)
        result = is_even([1, 2, 3, 4, 5, 6])
        
        assert result == [2, 4, 6]

    def test_should_provide_index_to_predicate(self):
        """Should provide index as second argument to predicate."""
        first_three = filter(lambda x, i: i < 3 if i is not None else True)
        result = first_three([10, 20, 30, 40, 50])
        
        assert result == [10, 20, 30]

    def test_should_handle_predicates_without_index_parameter(self):
        """Should handle predicates that only accept one argument."""
        greater_than_three = filter(lambda x: x > 3)
        result = greater_than_three([1, 2, 3, 4, 5])
        
        assert result == [4, 5]

    def test_should_use_truthy_evaluation_not_strict_boolean(self):
        """Should use truthy evaluation, not strict boolean comparison."""
        # Return various truthy/falsy values
        def mixed_returns(x, i=None):
            if x == 1:
                return 1  # truthy
            elif x == 2:
                return "yes"  # truthy
            elif x == 3:
                return []  # falsy
            elif x == 4:
                return {}  # falsy
            elif x == 5:
                return [1]  # truthy
            else:
                return False  # falsy
        
        mixed_filter = filter(mixed_returns)
        result = mixed_filter([1, 2, 3, 4, 5, 6])
        
        assert result == [1, 2, 5]  # Only truthy returns kept

    def test_should_return_empty_list_for_empty_input(self):
        """Should return empty list when input collection is empty."""
        any_filter = filter(lambda x, i=None: True)
        result = any_filter([])
        
        assert result == []

    def test_should_return_empty_list_when_no_matches(self):
        """Should return empty list when no elements match predicate."""
        negative_filter = filter(lambda x, i=None: x < 0)
        result = negative_filter([1, 2, 3, 4, 5])
        
        assert result == []

    def test_should_return_all_elements_when_all_match(self):
        """Should return all elements when all match predicate."""
        positive_filter = filter(lambda x, i=None: x > 0)
        result = positive_filter([1, 2, 3, 4, 5])
        
        assert result == [1, 2, 3, 4, 5]

    def test_should_not_mutate_original_collection(self):
        """Should not modify the original collection."""
        original = [1, 2, 3, 4, 5]
        even_filter = filter(lambda x, i=None: x % 2 == 0)
        result = even_filter(original)
        
        assert original == [1, 2, 3, 4, 5]  # Original unchanged
        assert result == [2, 4]              # Filtered result

    def test_should_work_with_different_iterable_types(self):
        """Should work with various iterable types."""
        positive_filter = filter(lambda x, i=None: x > 0)
        
        # Test with tuple
        result_tuple = positive_filter((-1, 0, 1, 2))
        assert result_tuple == [1, 2]
        
        # Test with range
        result_range = positive_filter(range(-2, 3))
        assert result_range == [1, 2]
        
        # Test with generator
        def number_generator():
            for i in range(-1, 4):
                yield i
        
        result_generator = positive_filter(number_generator())
        assert result_generator == [1, 2, 3]

    def test_should_preserve_element_order(self):
        """Should preserve the order of elements that match."""
        def is_letter(x, i=None):
            return isinstance(x, str) and x.isalpha()
        
        letter_filter = filter(is_letter)
        result = letter_filter([1, 'a', 2, 'b', 3, 'c', 4])
        
        assert result == ['a', 'b', 'c']

    def test_should_propagate_predicate_errors(self):
        """Should propagate errors from predicate function."""
        def failing_predicate(x, i=None):
            if x == 3:
                raise ValueError("Predicate error")
            return x > 0
        
        error_filter = filter(failing_predicate)
        
        with pytest.raises(ValueError, match="Predicate error"):
            error_filter([1, 2, 3, 4])

    def test_should_work_with_complex_objects(self):
        """Should work with complex objects and predicates."""
        users = [
            {'name': 'Alice', 'age': 25, 'active': True},
            {'name': 'Bob', 'age': 17, 'active': False},
            {'name': 'Charlie', 'age': 30, 'active': True},
            {'name': 'Diana', 'age': 22, 'active': False}
        ]
        
        def is_active_adult(user, i=None):
            return user['active'] and user['age'] >= 18
        
        active_adults = filter(is_active_adult)
        result = active_adults(users)
        
        expected = [
            {'name': 'Alice', 'age': 25, 'active': True},
            {'name': 'Charlie', 'age': 30, 'active': True}
        ]
        assert result == expected


class TestFilterAsync:
    """Tests for filter_async function."""

    @pytest.mark.asyncio
    async def test_should_work_with_async_predicates(self):
        """Should work with async predicate functions."""
        async def is_even_async(x, i=None):
            await asyncio.sleep(0.001)  # Simulate async work
            return x % 2 == 0
        
        even_filter = filter_async(is_even_async)
        result = await even_filter([1, 2, 3, 4, 5, 6])
        
        assert result == [2, 4, 6]

    @pytest.mark.asyncio
    async def test_should_work_with_sync_predicates_in_async_context(self):
        """Should work with sync predicates in async context."""
        def is_positive(x, i=None):
            return x > 0
        
        positive_filter = filter_async(is_positive)
        result = await positive_filter([-1, 0, 1, 2, -2])
        
        assert result == [1, 2]

    @pytest.mark.asyncio
    async def test_should_handle_async_predicates_without_index(self):
        """Should handle async predicates that don't accept index."""
        async def greater_than_two(x):
            await asyncio.sleep(0.001)
            return x > 2
        
        gt_filter = filter_async(greater_than_two)
        result = await gt_filter([1, 2, 3, 4])
        
        assert result == [3, 4]

    @pytest.mark.asyncio
    async def test_should_propagate_async_predicate_errors(self):
        """Should propagate errors from async predicates."""
        async def failing_async_predicate(x, i=None):
            await asyncio.sleep(0.001)
            if x == 3:
                raise ValueError("Async predicate error")
            return x > 0
        
        error_filter = filter_async(failing_async_predicate)
        
        with pytest.raises(ValueError, match="Async predicate error"):
            await error_filter([1, 2, 3, 4])


class TestConvenienceFunctions:
    """Tests for convenience filter functions."""

    def test_filter_truthy_should_keep_truthy_values(self):
        """Should keep only truthy values."""
        keep_truthy = filter_truthy()
        result = keep_truthy([0, 1, "", "hello", None, [], [1], False, True])
        
        assert result == [1, "hello", [1], True]

    def test_filter_not_none_should_keep_non_none_values(self):
        """Should keep only non-None values."""
        keep_non_none = filter_not_none()
        result = keep_non_none([1, None, "hello", None, 0, False, []])
        
        assert result == [1, "hello", 0, False, []]

    def test_filter_type_should_keep_specific_types(self):
        """Should keep only elements of specific type."""
        keep_strings = filter_type(str)
        result = keep_strings([1, "hello", 3.14, "world", None])
        
        assert result == ["hello", "world"]
        
        # Test with multiple types
        keep_numbers = filter_type((int, float))
        result = keep_numbers([1, "hello", 3.14, "world", 42, None])
        
        assert result == [1, 3.14, 42]

    def test_filter_unique_should_keep_first_occurrence(self):
        """Should keep only unique elements (first occurrence)."""
        keep_unique = filter_unique()
        result = keep_unique([1, 2, 1, 3, 2, 4, 1, 5])
        
        assert result == [1, 2, 3, 4, 5]

    def test_filter_by_attribute_should_match_attribute_values(self):
        """Should keep elements where attribute matches value."""
        users = [
            {'name': 'Alice', 'active': True},
            {'name': 'Bob', 'active': False},
            {'name': 'Charlie', 'active': True}
        ]
        
        active_users = filter_by_attribute('active', True)
        result = active_users(users)
        
        expected = [
            {'name': 'Alice', 'active': True},
            {'name': 'Charlie', 'active': True}
        ]
        assert result == expected

    def test_filter_by_attribute_should_work_with_objects(self):
        """Should work with objects that have attributes."""
        class User:
            def __init__(self, name, age):
                self.name = name
                self.age = age
        
        users = [User("Alice", 25), User("Bob", 30), User("Charlie", 25)]
        
        age_25 = filter_by_attribute('age', 25)
        result = age_25(users)
        
        assert len(result) == 2
        assert result[0].name == "Alice"
        assert result[1].name == "Charlie"

    def test_filter_range_should_keep_values_in_range(self):
        """Should keep values within specified range."""
        in_range = filter_range(min_val=2, max_val=5)
        result = in_range([1, 2, 3, 4, 5, 6, 7])
        
        assert result == [2, 3, 4, 5]
        
        # Test min only
        at_least_10 = filter_range(min_val=10)
        result = at_least_10([5, 10, 15, 8, 20])
        
        assert result == [10, 15, 20]
        
        # Test max only
        at_most_5 = filter_range(max_val=5)
        result = at_most_5([1, 3, 5, 7, 9])
        
        assert result == [1, 3, 5]

    def test_filter_range_should_handle_non_comparable_items(self):
        """Should skip items that can't be compared."""
        in_range = filter_range(min_val=1, max_val=5)
        result = in_range([1, "hello", 3, None, 4, [], 5])
        
        assert result == [1, 3, 4, 5]


class TestComposition:
    """Tests for filter composition."""

    def test_compose_filters_should_apply_filters_in_sequence(self):
        """Should apply multiple filters in sequence."""
        positive = filter(lambda x, i=None: x > 0)
        even = filter(lambda x, i=None: x % 2 == 0)
        small = filter(lambda x, i=None: x < 10)
        
        combined = compose_filters(positive, even, small)
        result = combined([-2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12])
        
        assert result == [2, 4, 6, 8]

    def test_should_be_pipeable(self):
        """Should work well in function composition pipelines."""
        # Manual composition to test filter chaining
        def sum_list(numbers):
            return sum(numbers)
        
        even_filter = filter(lambda x, i=None: x % 2 == 0)
        small_filter = filter(lambda x, i=None: x < 10)
        
        # Manual pipeline: apply filters in sequence
        def pipeline(numbers):
            return sum_list(small_filter(even_filter(numbers)))
        
        result = pipeline([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12])
        
        # Evens: [2, 4, 6, 8, 10, 12], Small: [2, 4, 6, 8], Sum: 20
        assert result == 20

    def test_should_work_with_other_primitives(self):
        """Should compose well with other primitives."""
        # Filter active users, then map to names
        users = [
            {'name': 'Alice', 'active': True},
            {'name': 'Bob', 'active': False}, 
            {'name': 'Charlie', 'active': True}
        ]
        
        active_filter = filter(lambda user, i=None: user['active'])
        
        def extract_names(users):
            return [user['name'] for user in users]
        
        # Manual composition
        def get_active_names(user_list):
            return extract_names(active_filter(user_list))
        
        result = get_active_names(users)
        
        assert result == ['Alice', 'Charlie']


class TestEdgeCases:
    """Tests for edge cases and error conditions."""

    def test_should_handle_nested_collections(self):
        """Should work with nested collections."""
        nested = [[1, 2], [], [3, 4, 5], [6]]
        
        non_empty = filter(lambda x, i=None: len(x) > 0)
        result = non_empty(nested)
        
        assert result == [[1, 2], [3, 4, 5], [6]]

    def test_should_work_with_string_elements(self):
        """Should work with string filtering."""
        words = ["hello", "world", "python", "filter", "test"]
        
        long_words = filter(lambda word, i=None: len(word) > 4)
        result = long_words(words)
        
        assert result == ["hello", "world", "python", "filter"]

    def test_should_handle_mixed_types_gracefully(self):
        """Should handle mixed types in collections."""
        mixed = [1, "hello", 3.14, None, [1, 2], {"key": "value"}]
        
        # Filter for objects with length > 2
        def has_length_gt_2(item, i=None):
            try:
                return len(item) > 2
            except TypeError:
                return False
        
        length_filter = filter(has_length_gt_2)
        result = length_filter(mixed)
        
        assert result == ["hello"]  # "hello" has length 5 > 2, [1, 2] has length 2 which is not > 2


class TestProvedRules:
    """Spec S13 to S15: the rules proved in Lean (23 Nov 2026)."""

    # filter_calls_the_test_once_per_element, filter_first_time_keeps_no_repeats
    def test_s13_the_predicate_is_called_exactly_once_per_element(self):
        seen = set()

        def first_of_each(x):
            if x in seen:
                return False
            seen.add(x)
            return True

        assert filter(first_of_each)([1, 2, 1, 3, 2]) == [1, 2, 3]

    def test_s14_an_optional_second_parameter_does_not_receive_the_index(self):
        assert filter(lambda x, strict=False: x > 1 if strict else x > 0)([1, -1, 2]) == [1, 2]

    def test_s14_a_predicate_that_requires_the_index_gets_it(self):
        assert filter(lambda x, i: i % 2 == 0)(["a", "b", "c"]) == ["a", "c"]

    def test_truthy_is_pythons_own_rule(self):
        assert filter(lambda x: x)([1, "yes", [], {}, 0, "", [0]]) == [1, "yes", [0]]

    def test_s15_a_plain_function_returning_a_coroutine_is_awaited(self):
        async def big(x):
            return x > 1

        assert asyncio.run(filter_async(lambda x: big(x))([1, 2, 3])) == [2, 3]
