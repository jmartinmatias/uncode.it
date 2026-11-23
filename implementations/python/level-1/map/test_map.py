"""
Tests for map primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    map, map_async, map_to_string, map_to_int, map_to_float,
    map_attribute, map_method, map_with_index, map_enumerate,
    map_safe, map_nested, chain_maps
)


class TestMap:
    """Tests for map function."""

    def test_should_transform_all_elements(self):
        """Should apply function to all elements and preserve collection length."""
        double = map(lambda x, i=None: x * 2)
        result = double([1, 2, 3, 4])
        
        assert result == [2, 4, 6, 8]
        assert len(result) == 4  # Preserves length

    def test_should_provide_index_to_function(self):
        """Should provide index as second argument to function."""
        with_index = map(lambda x, i: f"{i}:{x}")
        result = with_index(['a', 'b', 'c'])
        
        assert result == ['0:a', '1:b', '2:c']

    def test_should_handle_functions_without_index_parameter(self):
        """Should handle functions that only accept one argument."""
        square = map(lambda x: x ** 2)
        result = square([1, 2, 3, 4])
        
        assert result == [1, 4, 9, 16]

    def test_should_preserve_order(self):
        """Should preserve the order of elements in output."""
        reverse_string = map(lambda s, i=None: s[::-1])
        result = reverse_string(['hello', 'world', 'python'])
        
        assert result == ['olleh', 'dlrow', 'nohtyp']

    def test_should_return_empty_list_for_empty_input(self):
        """Should return empty list when input collection is empty."""
        any_transform = map(lambda x, i=None: x * 2)
        result = any_transform([])
        
        assert result == []

    def test_should_not_mutate_original_collection(self):
        """Should not modify the original collection."""
        original = [1, 2, 3, 4]
        double = map(lambda x, i=None: x * 2)
        result = double(original)
        
        assert original == [1, 2, 3, 4]  # Original unchanged
        assert result == [2, 4, 6, 8]    # New transformed result

    def test_should_work_with_different_iterable_types(self):
        """Should work with various iterable types."""
        double = map(lambda x, i=None: x * 2)
        
        # Test with tuple
        result_tuple = double((1, 2, 3))
        assert result_tuple == [2, 4, 6]
        
        # Test with range
        result_range = double(range(3))
        assert result_range == [0, 2, 4]
        
        # Test with generator
        def number_generator():
            for i in range(3):
                yield i + 1
        
        result_generator = double(number_generator())
        assert result_generator == [2, 4, 6]

    def test_should_handle_type_transformations(self):
        """Should handle transformations between different types."""
        # Number to string
        stringify = map(lambda x, i=None: str(x))
        result = stringify([1, 2, 3])
        assert result == ['1', '2', '3']
        
        # String to length
        get_length = map(lambda s, i=None: len(s))
        result = get_length(['hello', 'world', 'test'])
        assert result == [5, 5, 4]

    def test_should_propagate_function_errors(self):
        """Should propagate errors from transformation function."""
        def failing_transform(x, i=None):
            if x == 3:
                raise ValueError("Transform error")
            return x * 2
        
        error_mapper = map(failing_transform)
        
        with pytest.raises(ValueError, match="Transform error"):
            error_mapper([1, 2, 3, 4])

    def test_should_work_with_complex_transformations(self):
        """Should work with complex transformation logic."""
        def process_user(user, i):  # the index goes only to a function that requires it (spec, 23 Nov 2026)
            return {
                'id': i,
                'name': user['name'].upper(),
                'email': f"{user['name'].lower()}@example.com",
                'is_admin': user.get('admin', False)
            }
        
        users = [
            {'name': 'Alice', 'admin': True},
            {'name': 'Bob'},
            {'name': 'Charlie', 'admin': False}
        ]
        
        process_users = map(process_user)
        result = process_users(users)
        
        expected = [
            {'id': 0, 'name': 'ALICE', 'email': 'alice@example.com', 'is_admin': True},
            {'id': 1, 'name': 'BOB', 'email': 'bob@example.com', 'is_admin': False},
            {'id': 2, 'name': 'CHARLIE', 'email': 'charlie@example.com', 'is_admin': False}
        ]
        assert result == expected


class TestMapAsync:
    """Tests for map_async function."""

    @pytest.mark.asyncio
    async def test_should_work_with_async_functions(self):
        """Should work with async transformation functions."""
        async def async_double(x, i=None):
            await asyncio.sleep(0.001)  # Simulate async work
            return x * 2
        
        double_mapper = map_async(async_double)
        result = await double_mapper([1, 2, 3, 4])
        
        assert result == [2, 4, 6, 8]

    @pytest.mark.asyncio
    async def test_should_work_with_sync_functions_in_async_context(self):
        """Should work with sync functions in async context."""
        def sync_square(x, i=None):
            return x ** 2
        
        square_mapper = map_async(sync_square)
        result = await square_mapper([1, 2, 3, 4])
        
        assert result == [1, 4, 9, 16]

    @pytest.mark.asyncio
    async def test_should_handle_async_functions_without_index(self):
        """Should handle async functions that don't accept index."""
        async def async_increment(x):
            await asyncio.sleep(0.001)
            return x + 1
        
        increment_mapper = map_async(async_increment)
        result = await increment_mapper([1, 2, 3])
        
        assert result == [2, 3, 4]

    @pytest.mark.asyncio
    async def test_should_preserve_order_with_async_functions(self):
        """Should preserve order even with async functions."""
        async def async_process(x, i=None):
            # Variable delay to test order preservation
            await asyncio.sleep(0.001 * (5 - x))  # Slower for smaller numbers
            return f"processed_{x}"
        
        processor = map_async(async_process)
        result = await processor([1, 2, 3, 4, 5])
        
        assert result == ['processed_1', 'processed_2', 'processed_3', 'processed_4', 'processed_5']

    @pytest.mark.asyncio
    async def test_should_propagate_async_function_errors(self):
        """Should propagate errors from async functions."""
        async def failing_async_transform(x, i=None):
            await asyncio.sleep(0.001)
            if x == 3:
                raise ValueError("Async transform error")
            return x * 2
        
        error_mapper = map_async(failing_async_transform)
        
        with pytest.raises(ValueError, match="Async transform error"):
            await error_mapper([1, 2, 3, 4])


class TestConvenienceFunctions:
    """Tests for convenience map functions."""

    def test_map_to_string_should_convert_to_strings(self):
        """Should convert all elements to strings."""
        to_strings = map_to_string()
        result = to_strings([1, 2.5, True, None])
        
        assert result == ['1', '2.5', 'True', 'None']

    def test_map_to_int_should_convert_to_integers(self):
        """Should convert all elements to integers."""
        to_ints = map_to_int()
        result = to_ints(['1', '2', '3'])
        
        assert result == [1, 2, 3]
        
        # Test conversion from floats
        result = to_ints([1.0, 2.9, 3.1])
        assert result == [1, 2, 3]

    def test_map_to_int_should_raise_on_invalid_conversion(self):
        """Should raise ValueError for elements that can't be converted."""
        to_ints = map_to_int()
        
        with pytest.raises(ValueError):
            to_ints(['1', 'invalid', '3'])

    def test_map_to_float_should_convert_to_floats(self):
        """Should convert all elements to floats."""
        to_floats = map_to_float()
        result = to_floats(['1.5', '2', '3.14'])
        
        assert result == [1.5, 2.0, 3.14]

    def test_map_attribute_should_extract_attributes_from_dicts(self):
        """Should extract attributes from dictionary objects."""
        users = [
            {'name': 'Alice', 'age': 25},
            {'name': 'Bob', 'age': 30},
            {'name': 'Charlie', 'age': 35}
        ]
        
        get_names = map_attribute('name')
        result = get_names(users)
        
        assert result == ['Alice', 'Bob', 'Charlie']

    def test_map_attribute_should_extract_attributes_from_objects(self):
        """Should extract attributes from object instances."""
        class User:
            def __init__(self, name, age):
                self.name = name
                self.age = age
        
        users = [User('Alice', 25), User('Bob', 30)]
        
        get_names = map_attribute('name')
        result = get_names(users)
        
        assert result == ['Alice', 'Bob']

    def test_map_attribute_should_raise_on_missing_attribute(self):
        """Should raise AttributeError for missing attributes."""
        users = [{'name': 'Alice'}, {'age': 30}]  # Second dict missing 'name'
        
        get_names = map_attribute('name')
        
        with pytest.raises(AttributeError, match="Item does not have attribute 'name'"):
            get_names(users)

    def test_map_method_should_call_methods_on_elements(self):
        """Should call specified method on each element."""
        words = ['hello', 'WORLD', 'Python']
        
        to_upper = map_method('upper')
        result = to_upper(words)
        
        assert result == ['HELLO', 'WORLD', 'PYTHON']

    def test_map_method_should_pass_arguments_to_method(self):
        """Should pass arguments to the called method."""
        words = ['hello world', 'python programming']
        
        split_on_space = map_method('split', ' ')
        result = split_on_space(words)
        
        assert result == [['hello', 'world'], ['python', 'programming']]

    def test_map_with_index_should_create_index_tuples(self):
        """Should create tuples of (index, element)."""
        add_indices = map_with_index()
        result = add_indices(['a', 'b', 'c'])
        
        assert result == [(0, 'a'), (1, 'b'), (2, 'c')]

    def test_map_enumerate_should_enumerate_with_custom_start(self):
        """Should enumerate elements with custom starting index."""
        enumerate_from_1 = map_enumerate(start=1)
        result = enumerate_from_1(['a', 'b', 'c'])
        
        assert result == [(1, 'a'), (2, 'b'), (3, 'c')]

    def test_map_safe_should_handle_errors_gracefully(self):
        """Should return default value on transformation errors."""
        safe_int = map_safe(int, default_value=0)
        result = safe_int(['1', '2', 'invalid', '4'])
        
        assert result == [1, 2, 0, 4]

    def test_map_safe_should_work_without_default(self):
        """Should use None as default when no default_value provided."""
        safe_int = map_safe(int)
        result = safe_int(['1', 'invalid', '3'])
        
        assert result == [1, None, 3]

    def test_map_nested_should_transform_nested_collections(self):
        """Should apply transformation to elements in nested collections."""
        nested = [[1, 2], [3, 4, 5], [6]]
        
        double_nested = map_nested(lambda x: x * 2)
        result = double_nested(nested)
        
        assert result == [[2, 4], [6, 8, 10], [12]]


class TestComposition:
    """Tests for map composition and chaining."""

    def test_chain_maps_should_apply_transformations_in_sequence(self):
        """Should apply multiple map functions in sequence."""
        double = map(lambda x, i=None: x * 2)
        to_string = map(lambda x, i=None: str(x))
        add_prefix = map(lambda x, i=None: f"value_{x}")
        
        chained = chain_maps(double, to_string, add_prefix)
        result = chained([1, 2, 3])
        
        assert result == ['value_2', 'value_4', 'value_6']

    def test_should_be_pipeable(self):
        """Should work well in function composition pipelines."""
        # Manual composition to test map chaining
        double = map(lambda x, i=None: x * 2)
        stringify = map(lambda x, i=None: str(x))
        add_prefix = map(lambda x, i=None: f"num_{x}")
        
        # Manual pipeline
        def pipeline(numbers):
            return add_prefix(stringify(double(numbers)))
        
        result = pipeline([1, 2, 3])
        
        assert result == ['num_2', 'num_4', 'num_6']

    def test_should_work_with_filter_combinations(self):
        """Should compose well with filter operations."""
        # Simulate filter operation manually
        def filter_evens(numbers):
            return [x for x in numbers if x % 2 == 0]
        
        # Filter evens, then double them
        numbers = [1, 2, 3, 4, 5, 6, 7, 8]
        
        double = map(lambda x, i=None: x * 2)
        
        # Manual composition
        def process_evens(nums):
            return double(filter_evens(nums))
        
        result = process_evens(numbers)
        
        assert result == [4, 8, 12, 16]  # [2,4,6,8] doubled


class TestEdgeCases:
    """Tests for edge cases and special scenarios."""

    def test_should_handle_none_values(self):
        """Should handle None values in collections."""
        add_default = map(lambda x, i=None: x if x is not None else 'default')
        result = add_default([1, None, 3, None, 5])
        
        assert result == [1, 'default', 3, 'default', 5]

    def test_should_work_with_mixed_types(self):
        """Should work with collections containing mixed types."""
        def describe_type(x, i=None):
            return f"{type(x).__name__}: {x}"
        
        describe = map(describe_type)
        result = describe([1, 'hello', [1, 2], {'key': 'value'}])
        
        assert result == [
            "int: 1",
            "str: hello",
            "list: [1, 2]",
            "dict: {'key': 'value'}"
        ]

    def test_should_handle_large_collections_efficiently(self):
        """Should handle large collections efficiently."""
        # Test with a reasonably large collection
        large_collection = range(10000)
        
        increment = map(lambda x, i=None: x + 1)
        result = increment(large_collection)
        
        # Just test a few values to verify correctness
        assert len(result) == 10000
        assert result[0] == 1
        assert result[100] == 101
        assert result[-1] == 10000

    def test_should_preserve_custom_object_transformations(self):
        """Should work correctly with custom object transformations."""
        class Point:
            def __init__(self, x, y):
                self.x = x
                self.y = y
            
            def __eq__(self, other):
                return self.x == other.x and self.y == other.y
        
        points = [Point(1, 2), Point(3, 4), Point(5, 6)]
        
        # Transform to distance from origin
        distance_from_origin = map(lambda p, i=None: (p.x ** 2 + p.y ** 2) ** 0.5)
        result = distance_from_origin(points)
        
        expected = [
            (1**2 + 2**2)**0.5,  # ~2.236
            (3**2 + 4**2)**0.5,  # 5.0
            (5**2 + 6**2)**0.5   # ~7.811
        ]
        
        # Compare with some tolerance for floating point arithmetic
        for i, (actual, expect) in enumerate(zip(result, expected)):
            assert abs(actual - expect) < 0.001, f"Mismatch at index {i}"


class TestProvedRules:
    """Spec S13 to S15: the rules proved in Lean (23 Nov 2026)."""

    def test_s13_fn_is_called_exactly_once_per_element_in_order(self):
        seen = []
        assert map(lambda x: seen.append(x) or x.upper())(["a", "b", "c"]) == ["A", "B", "C"]
        assert seen == ["a", "b", "c"]

    def test_s14_an_optional_second_parameter_does_not_receive_the_index(self):
        assert map(round)([1.26, 2.57, 3.14159]) == [1, 3, 3]
        assert map(lambda x, y=10: x + y)([1, 2]) == [11, 12]
        assert map(lambda *args: args)([5, 6]) == [(5,), (6,)]

    def test_s14_a_function_that_requires_the_index_gets_it(self):
        assert map(lambda x, i: (i, x))(["a", "b"]) == [(0, "a"), (1, "b")]

    def test_s15_a_plain_function_returning_a_coroutine_is_awaited(self):
        async def inc(x):
            return x + 1

        assert asyncio.run(map_async(lambda x: inc(x))([1, 2])) == [2, 3]
