"""
Tests for pipe primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import pipe, pipe_async, compose


class TestPipe:
    """Tests for pipe function."""

    def test_should_return_identity_for_empty_pipe(self):
        """Empty pipe should return identity function."""
        identity = pipe()
        
        assert identity(42) == 42
        assert identity("hello") == "hello"
        assert identity([1, 2, 3]) == [1, 2, 3]

    def test_should_return_single_function_for_single_function_pipe(self):
        """Single function pipe should return that function."""
        add_one = lambda x: x + 1
        piped = pipe(add_one)
        
        assert piped(5) == 6
        assert piped is add_one  # Should be the same function

    @pytest.mark.parametrize("input_val,expected", [
        (5, '12'),    # (5+1)*2 = 12 -> '12'
        (0, '2'),     # (0+1)*2 = 2 -> '2' 
        (-3, '-4'),   # (-3+1)*2 = -4 -> '-4'
    ])
    def test_should_compose_functions_left_to_right(self, input_val, expected):
        """Should execute functions left-to-right."""
        add_one = lambda x: x + 1
        double = lambda x: x * 2  
        stringify = lambda x: str(x)
        
        transform = pipe(add_one, double, stringify)
        result = transform(input_val)
        
        assert result == expected

    def test_should_handle_different_types_through_chain(self):
        """Should handle type transformations through the chain."""
        # int -> str -> list -> int
        to_string = lambda x: str(x)
        to_char_list = lambda s: list(s)
        get_length = lambda lst: len(lst)
        
        transform = pipe(to_string, to_char_list, get_length)
        
        assert transform(123) == 3     # '123' -> ['1','2','3'] -> 3
        assert transform(45) == 2      # '45' -> ['4','5'] -> 2

    def test_should_work_with_complex_data_structures(self):
        """Should work with dictionaries, lists, and complex operations."""
        users = [
            {'name': 'Alice', 'age': 25},
            {'name': 'Bob', 'age': 17},
            {'name': 'Charlie', 'age': 30}
        ]
        
        # Filter adults -> extract names -> sort -> join
        get_adults = lambda users: [u for u in users if u['age'] >= 18]
        extract_names = lambda users: [u['name'] for u in users]
        sort_names = lambda names: sorted(names)
        join_names = lambda names: ', '.join(names)
        
        transform = pipe(get_adults, extract_names, sort_names, join_names)
        result = transform(users)
        
        assert result == "Alice, Charlie"

    def test_should_preserve_immutability(self):
        """Should not mutate original data structures."""
        original = [3, 1, 4, 1, 5]
        
        # Create new list operations (don't mutate)
        sort_list = lambda lst: sorted(lst)
        add_zero = lambda lst: lst + [0]
        
        transform = pipe(sort_list, add_zero)
        result = transform(original)
        
        assert original == [3, 1, 4, 1, 5]  # Original unchanged
        assert result == [1, 1, 3, 4, 5, 0]  # New result

    def test_should_propagate_errors(self):
        """Should stop execution and propagate errors when functions fail."""
        add_one = lambda x: x + 1
        divide_by_zero = lambda x: x / 0  # Will raise ZeroDivisionError
        multiply_by_two = lambda x: x * 2
        
        transform = pipe(add_one, divide_by_zero, multiply_by_two)
        
        with pytest.raises(ZeroDivisionError):
            transform(5)

    def test_should_work_with_many_functions(self):
        """Should handle long function chains efficiently."""
        # Chain of 10 functions
        functions = [lambda x, i=i: x + i for i in range(10)]
        transform = pipe(*functions)
        
        # Should add 0+1+2+...+9 = 45
        result = transform(0)
        assert result == 45

    def test_should_be_composable_with_other_pipes(self):
        """Pipes should be composable with other pipes."""
        # First transformation
        add_one = lambda x: x + 1
        double = lambda x: x * 2
        first_transform = pipe(add_one, double)
        
        # Second transformation  
        stringify = lambda x: str(x)
        add_suffix = lambda s: s + "!"
        second_transform = pipe(stringify, add_suffix)
        
        # Combine pipes
        full_transform = pipe(first_transform, second_transform)
        
        assert full_transform(5) == "12!"  # (5+1)*2 = 12 -> "12!"


class TestPipeAsync:
    """Tests for pipe_async function."""

    @pytest.mark.asyncio
    async def test_should_handle_async_functions(self):
        """Should work with async functions."""
        async def add_one_async(x):
            await asyncio.sleep(0.001)
            return x + 1
        
        async def double_async(x):
            await asyncio.sleep(0.001)
            return x * 2
        
        async def stringify_async(x):
            await asyncio.sleep(0.001)
            return str(x)
        
        transform = pipe_async(add_one_async, double_async, stringify_async)
        result = await transform(5)
        
        assert result == '12'

    @pytest.mark.asyncio
    async def test_should_handle_mixed_sync_and_async_functions(self):
        """Should work with mixed sync and async functions."""
        async def add_one_async(x):
            await asyncio.sleep(0.001)
            return x + 1
        
        def double_sync(x):
            return x * 2
        
        async def stringify_async(x):
            await asyncio.sleep(0.001)
            return str(x)
        
        transform = pipe_async(add_one_async, double_sync, stringify_async)
        result = await transform(5)
        
        assert result == '12'

    @pytest.mark.asyncio 
    async def test_should_return_async_identity_for_empty_pipe(self):
        """Empty async pipe should return async identity function."""
        identity = pipe_async()
        
        result = await identity(42)
        assert result == 42

    @pytest.mark.asyncio
    async def test_should_wrap_single_sync_function_in_async(self):
        """Single sync function should be wrapped in async."""
        add_one = lambda x: x + 1
        wrapped = pipe_async(add_one)
        
        result = await wrapped(5)
        assert result == 6

    @pytest.mark.asyncio
    async def test_should_propagate_async_errors(self):
        """Should propagate errors from async functions."""
        async def add_one_async(x):
            await asyncio.sleep(0.001)
            return x + 1
        
        async def divide_by_zero_async(x):
            await asyncio.sleep(0.001)
            return x / 0
        
        async def multiply_by_two_async(x):
            await asyncio.sleep(0.001)
            return x * 2
        
        transform = pipe_async(add_one_async, divide_by_zero_async, multiply_by_two_async)
        
        with pytest.raises(ZeroDivisionError):
            await transform(5)


class TestCompose:
    """Tests for compose function (right-to-left composition)."""

    def test_should_compose_functions_right_to_left(self):
        """Should execute functions right-to-left (opposite of pipe)."""
        add_one = lambda x: x + 1
        double = lambda x: x * 2
        stringify = lambda x: str(x)
        
        # In compose: stringify(add_one(double(x)))
        # So: 5 -> double -> 10 -> add_one -> 11 -> stringify -> '11'
        transform = compose(stringify, add_one, double)
        result = transform(5)
        
        assert result == '11'
        
        # Compare with pipe (left-to-right)
        pipe_transform = pipe(double, add_one, stringify)  
        pipe_result = pipe_transform(5)
        
        assert pipe_result == '11'
        assert result == pipe_result  # Should be the same

    def test_should_be_equivalent_to_reversed_pipe(self):
        """Compose should be equivalent to pipe with reversed arguments."""
        add_one = lambda x: x + 1
        double = lambda x: x * 2
        triple = lambda x: x * 3
        
        composed = compose(triple, double, add_one)
        piped = pipe(add_one, double, triple)
        
        test_value = 5
        assert composed(test_value) == piped(test_value)


class TestProvedRules:
    """Spec S13, S14: the rules proved in Lean (23 Nov 2026)."""

    def test_s13_pipes_join_end_to_end(self):
        f, g, h = (lambda x: x + 1), (lambda x: x * 3), (lambda x: x - 2)
        assert pipe(pipe(f, g), pipe(h))(5) == pipe(f, g, h)(5) == 16

    def test_s14_a_plain_function_returning_a_coroutine_is_awaited(self):
        async def inc(x):
            return x + 1

        assert asyncio.run(pipe_async(lambda x: inc(x), lambda x: x * 2)(1)) == 4
        assert asyncio.run(pipe_async(lambda x: inc(x))(1)) == 2
