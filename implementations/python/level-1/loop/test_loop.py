"""
Tests for loop primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    map_over, filter_by, reduce_into, iterate_until, iterate_until_report,
    map_over_async, filter_by_async, reduce_into_async,
    map_with_filter, take_while, drop_while
)


class TestMapOver:
    """Tests for map_over function."""

    def test_should_transform_all_elements(self):
        """Should apply function to all elements and return new list."""
        double = map_over(lambda x, i: x * 2)
        result = double([1, 2, 3, 4])
        
        assert result == [2, 4, 6, 8]

    def test_should_provide_index_to_function(self):
        """Should provide index as second argument to function."""
        with_index = map_over(lambda x, i: f"{i}:{x}")
        result = with_index(['a', 'b', 'c'])
        
        assert result == ['0:a', '1:b', '2:c']

    def test_should_work_with_empty_list(self):
        """Should handle empty lists gracefully."""
        double = map_over(lambda x, i: x * 2)
        result = double([])
        
        assert result == []

    def test_should_work_with_different_types(self):
        """Should work with transformations between different types."""
        stringify = map_over(lambda x, i: f"item_{i}_{x}")
        result = stringify([10, 20, 30])
        
        assert result == ['item_0_10', 'item_1_20', 'item_2_30']

    def test_should_not_mutate_original(self):
        """Should not modify the original collection."""
        original = [1, 2, 3]
        double = map_over(lambda x, i: x * 2)
        result = double(original)
        
        assert original == [1, 2, 3]  # Original unchanged
        assert result == [2, 4, 6]    # New result

    def test_should_work_with_other_iterables(self):
        """Should work with other iterable types."""
        double = map_over(lambda x, i: x * 2)
        
        # Test with tuple
        result_tuple = double((1, 2, 3))
        assert result_tuple == [2, 4, 6]
        
        # Test with range
        result_range = double(range(3))
        assert result_range == [0, 2, 4]


class TestFilterBy:
    """Tests for filter_by function."""

    def test_should_filter_elements_by_predicate(self):
        """Should keep only elements that match predicate."""
        evens = filter_by(lambda x, i: x % 2 == 0)
        result = evens([1, 2, 3, 4, 5])
        
        assert result == [2, 4]

    def test_should_provide_index_to_predicate(self):
        """Should provide index as second argument to predicate."""
        first_three = filter_by(lambda x, i: i < 3)
        result = first_three([10, 20, 30, 40, 50])
        
        assert result == [10, 20, 30]

    def test_should_return_empty_list_when_no_matches(self):
        """Should return empty list when no elements match."""
        negatives = filter_by(lambda x, i: x < 0)
        result = negatives([1, 2, 3, 4])
        
        assert result == []

    def test_should_return_all_elements_when_all_match(self):
        """Should return all elements when all match predicate."""
        positives = filter_by(lambda x, i: x > 0)
        result = positives([1, 2, 3, 4])
        
        assert result == [1, 2, 3, 4]

    def test_should_not_mutate_original(self):
        """Should not modify the original collection."""
        original = [1, 2, 3, 4, 5]
        evens = filter_by(lambda x, i: x % 2 == 0)
        result = evens(original)
        
        assert original == [1, 2, 3, 4, 5]  # Original unchanged
        assert result == [2, 4]              # Filtered result


class TestReduceInto:
    """Tests for reduce_into function."""

    def test_should_reduce_to_single_value(self):
        """Should reduce collection to single accumulated value."""
        sum_all = reduce_into(lambda acc, x, i: acc + x, 0)
        result = sum_all([1, 2, 3, 4])
        
        assert result == 10

    def test_should_provide_index_to_reducer(self):
        """Should provide index as third argument to reducer."""
        concat_with_index = reduce_into(lambda acc, x, i: acc + f"[{i}]{x}", "")
        result = concat_with_index(['a', 'b', 'c'])
        
        assert result == "[0]a[1]b[2]c"

    def test_should_use_initial_value(self):
        """Should start with provided initial value."""
        product = reduce_into(lambda acc, x, i: acc * x, 1)
        result = product([2, 3, 4])
        
        assert result == 24  # 1 * 2 * 3 * 4

    def test_should_handle_empty_collection(self):
        """Should return initial value for empty collection."""
        sum_all = reduce_into(lambda acc, x, i: acc + x, 100)
        result = sum_all([])
        
        assert result == 100

    def test_should_work_with_complex_accumulation(self):
        """Should work with complex accumulator types."""
        collect_stats = reduce_into(
            lambda acc, x, i: {
                'sum': acc['sum'] + x,
                'count': acc['count'] + 1,
                'max': max(acc['max'], x),
                'items': acc['items'] + [x]
            },
            {'sum': 0, 'count': 0, 'max': float('-inf'), 'items': []}
        )
        
        result = collect_stats([3, 1, 4, 1, 5])
        
        assert result == {
            'sum': 14,
            'count': 5,
            'max': 5,
            'items': [3, 1, 4, 1, 5]
        }


class TestIterateUntil:
    """Tests for iterate_until function."""

    def test_should_iterate_until_condition_met(self):
        """Should repeatedly apply step until done condition is true."""
        countdown = iterate_until(
            lambda x: x - 1,
            lambda x: x <= 0
        )
        result = countdown(5)
        
        assert result == 0

    def test_should_respect_max_iterations(self):
        """Should stop at max_iter to prevent infinite loops."""
        infinite_step = iterate_until(
            lambda x: x + 1,  # Always increases
            lambda x: False,  # Never done
            max_iter=10
        )
        result = infinite_step(0)
        
        assert result == 10  # Should stop after 10 iterations

    def test_should_work_with_complex_state(self):
        """Should work with complex state objects."""
        # Fibonacci sequence until number exceeds 100
        fibonacci = iterate_until(
            lambda state: (state[1], state[0] + state[1]),
            lambda state: state[1] > 100
        )
        result = fibonacci((0, 1))
        
        assert result[1] == 144  # First fibonacci number > 100

    def test_should_return_initial_if_already_done(self):
        """Should return initial state if already meets done condition."""
        no_op = iterate_until(
            lambda x: x + 1,
            lambda x: x >= 5
        )
        result = no_op(10)  # Already >= 5
        
        assert result == 10

    def test_should_handle_stateful_iterations(self):
        """Should handle iterations that modify complex state."""
        # Simulate processing a queue
        process_queue = iterate_until(
            lambda state: {
                'queue': state['queue'][1:],  # Remove first item
                'processed': state['processed'] + [state['queue'][0]] if state['queue'] else state['processed']
            },
            lambda state: len(state['queue']) == 0
        )
        
        initial_state = {
            'queue': ['a', 'b', 'c'],
            'processed': []
        }
        
        result = process_queue(initial_state)
        
        assert result['queue'] == []
        assert result['processed'] == ['a', 'b', 'c']


class TestAsyncVersions:
    """Tests for async versions of loop functions."""

    @pytest.mark.asyncio
    async def test_map_over_async_with_async_function(self):
        """Should work with async transformation functions."""
        async def async_double(x, i):
            await asyncio.sleep(0.001)
            return x * 2
        
        mapper = map_over_async(async_double)
        result = await mapper([1, 2, 3])
        
        assert result == [2, 4, 6]

    @pytest.mark.asyncio
    async def test_map_over_async_with_sync_function(self):
        """Should work with sync functions in async context."""
        def sync_double(x, i):
            return x * 2
        
        mapper = map_over_async(sync_double)
        result = await mapper([1, 2, 3])
        
        assert result == [2, 4, 6]

    @pytest.mark.asyncio
    async def test_filter_by_async_with_async_predicate(self):
        """Should work with async predicate functions."""
        async def async_is_even(x, i):
            await asyncio.sleep(0.001)
            return x % 2 == 0
        
        filterer = filter_by_async(async_is_even)
        result = await filterer([1, 2, 3, 4, 5])
        
        assert result == [2, 4]

    @pytest.mark.asyncio
    async def test_reduce_into_async_with_async_reducer(self):
        """Should work with async reducer functions."""
        async def async_sum(acc, x, i):
            await asyncio.sleep(0.001)
            return acc + x
        
        reducer = reduce_into_async(async_sum, 0)
        result = await reducer([1, 2, 3, 4])
        
        assert result == 10


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    def test_map_with_filter_should_transform_and_filter(self):
        """Should transform and filter in one pass."""
        # Double even numbers, filter out odd
        transform_evens = map_with_filter(lambda x, i: x * 2 if x % 2 == 0 else None)
        result = transform_evens([1, 2, 3, 4, 5])
        
        assert result == [4, 8]

    def test_take_while_should_stop_at_first_false(self):
        """Should take elements while predicate is true, stop at first false."""
        take_small = take_while(lambda x, i: x < 5)
        result = take_small([1, 2, 3, 6, 1, 2])
        
        assert result == [1, 2, 3]  # Stops at 6

    def test_take_while_should_take_all_if_all_match(self):
        """Should take all elements if they all match."""
        take_positive = take_while(lambda x, i: x > 0)
        result = take_positive([1, 2, 3, 4])
        
        assert result == [1, 2, 3, 4]

    def test_drop_while_should_keep_after_first_false(self):
        """Should drop elements while predicate is true, keep the rest."""
        drop_small = drop_while(lambda x, i: x < 5)
        result = drop_small([1, 2, 3, 6, 1, 2])
        
        assert result == [6, 1, 2]  # Starts keeping from 6

    def test_drop_while_should_return_all_if_first_is_false(self):
        """Should return all elements if first doesn't match predicate."""
        drop_negative = drop_while(lambda x, i: x < 0)
        result = drop_negative([1, 2, 3, 4])
        
        assert result == [1, 2, 3, 4]


class TestComposability:
    """Tests for composing loop functions together."""

    def test_should_compose_multiple_operations(self):
        """Should compose multiple loop operations together."""
        # Process: filter evens, double them, sum
        evens = filter_by(lambda x, i: x % 2 == 0)
        doubled = map_over(lambda x, i: x * 2)
        summed = reduce_into(lambda acc, x, i: acc + x, 0)
        
        # Compose manually
        def process(numbers):
            return summed(doubled(evens(numbers)))
        
        result = process([1, 2, 3, 4, 5, 6])
        
        # Evens: [2, 4, 6], Doubled: [4, 8, 12], Sum: 24
        assert result == 24

    def test_should_work_with_complex_data_transformations(self):
        """Should handle complex data transformation pipelines."""
        users = [
            {'name': 'Alice', 'age': 25, 'active': True},
            {'name': 'Bob', 'age': 17, 'active': False},
            {'name': 'Charlie', 'age': 30, 'active': True},
            {'name': 'Diana', 'age': 22, 'active': True}
        ]
        
        # Filter active adults, extract names, create greeting
        active_adults = filter_by(lambda user, i: user['active'] and user['age'] >= 18)
        names = map_over(lambda user, i: user['name'])
        greetings = map_over(lambda name, i: f"Hello, {name}!")
        
        def create_greetings(user_list):
            return greetings(names(active_adults(user_list)))
        
        result = create_greetings(users)
        
        assert result == ['Hello, Alice!', 'Hello, Charlie!', 'Hello, Diana!']


class TestProvedRules:
    """The spec's own one-argument examples, and S13 to S16 (23 Nov 2026)."""

    def test_s1_s4_s6_the_one_argument_forms_work_as_the_spec_writes_them(self):
        import operator
        assert map_over(lambda x: x * 2)([1, 2, 3]) == [2, 4, 6]
        assert map_over(str.upper)(["a", "b"]) == ["A", "B"]
        assert filter_by(lambda x: x > 2)([1, 2, 3, 4]) == [3, 4]
        assert reduce_into(lambda acc, x: acc + x, 0)([1, 2, 3]) == 6
        assert reduce_into(operator.add, 0)([1, 2, 3]) == 6

    def test_a_function_that_requires_the_index_still_gets_it(self):
        assert map_over(lambda x, i: f"{i}:{x}")(["a", "b"]) == ["0:a", "1:b"]
        assert filter_by(lambda x, i: i % 2 == 0)(["a", "b", "c"]) == ["a", "c"]
        assert reduce_into(lambda acc, x, i: acc + [i], [])(["a", "b"]) == [0, 1]

    def test_s13_the_reporting_form_says_how_it_ended(self):
        assert iterate_until_report(lambda n: n - 1, lambda n: n <= 0, 100)(5) == {"state": 0, "done": True, "steps": 5}
        assert iterate_until_report(lambda n: n + 1, lambda n: False, 100)(0) == {"state": 100, "done": False, "steps": 100}

    def test_s14_a_state_that_already_satisfies_the_condition_is_not_stepped(self):
        steps = []
        assert iterate_until(lambda n: steps.append(1) or n + 1, lambda n: True)(7) == 7
        assert not steps

    def test_s15_a_limit_of_zero_takes_no_step(self):
        assert iterate_until_report(lambda n: n + 1, lambda n: False, 0)(5) == {"state": 5, "done": False, "steps": 0}
        assert iterate_until(lambda n: n + 1, lambda n: False, 0)(5) == 5

    def test_s16_a_plain_function_returning_a_coroutine_is_awaited(self):
        async def inc(x):
            return x + 1

        async def big(x):
            return x > 1

        async def add(acc, x):
            return acc + x

        assert asyncio.run(map_over_async(lambda x: inc(x))([1, 2])) == [2, 3]
        assert asyncio.run(filter_by_async(lambda x: big(x))([1, 2, 3])) == [2, 3]
        assert asyncio.run(reduce_into_async(lambda acc, x: add(acc, x), 0)([1, 2, 3])) == 6
