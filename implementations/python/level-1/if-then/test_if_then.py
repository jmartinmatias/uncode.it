"""
Tests for if-then primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import if_then, if_then_async


class TestIfThen:
    """Tests for if_then function."""

    @pytest.mark.parametrize("value,expected", [
        (5, 10),      # positive -> double
        (-3, -1.5),   # negative -> halve  
        (0, 0),       # zero -> halve
    ])
    def test_should_execute_correct_branch_based_on_predicate(self, value, expected):
        """Should execute then_branch when predicate is True, else_branch when False."""
        is_positive = lambda x: x > 0
        double = lambda x: x * 2
        halve = lambda x: x / 2
        
        conditional = if_then(is_positive, double, halve)
        result = conditional(value)
        
        assert result == expected

    def test_should_return_none_when_predicate_false_and_no_else_branch(self):
        """Should return None when predicate is False and no else_branch provided."""
        is_positive = lambda x: x > 0
        double = lambda x: x * 2
        
        conditional = if_then(is_positive, double)
        result = conditional(-5)
        
        assert result is None

    def test_should_work_with_string_operations(self):
        """Should work with string predicates and operations."""
        is_long = lambda s: len(s) > 5
        upper = lambda s: s.upper()
        lower = lambda s: s.lower()
        
        conditional = if_then(is_long, upper, lower)
        
        assert conditional("hello world") == "HELLO WORLD"
        assert conditional("hi") == "hi"

    def test_should_be_composable(self):
        """Should be composable with other functions."""
        is_even = lambda x: x % 2 == 0
        add_one = lambda x: x + 1
        multiply_by_three = lambda x: x * 3
        
        first_conditional = if_then(is_even, add_one, multiply_by_three)
        
        # Compose with another function
        double = lambda x: x * 2
        composed = lambda x: double(first_conditional(x))
        
        assert composed(4) == 10   # even: (4 + 1) * 2 = 10
        assert composed(3) == 18   # odd: (3 * 3) * 2 = 18

    def test_should_preserve_input_purity(self):
        """Should not mutate input values."""
        original_list = [1, 2, 3]
        
        is_short = lambda lst: len(lst) < 5
        append_item = lambda lst: lst + [4]  # Creates new list
        clear_list = lambda lst: []
        
        conditional = if_then(is_short, append_item, clear_list)
        result = conditional(original_list)
        
        assert original_list == [1, 2, 3]  # Original unchanged
        assert result == [1, 2, 3, 4]      # Result is new list

    def test_should_handle_complex_predicates(self):
        """Should handle complex predicate functions."""
        def is_valid_user(user):
            return (
                isinstance(user, dict) and 
                'name' in user and 
                'age' in user and 
                user['age'] >= 18
            )
        
        get_greeting = lambda user: f"Hello, {user['name']}!"
        get_rejection = lambda user: "Access denied"
        
        conditional = if_then(is_valid_user, get_greeting, get_rejection)
        
        valid_user = {'name': 'Alice', 'age': 25}
        invalid_user = {'name': 'Bob', 'age': 16}
        malformed_user = {'name': 'Charlie'}
        
        assert conditional(valid_user) == "Hello, Alice!"
        assert conditional(invalid_user) == "Access denied"
        assert conditional(malformed_user) == "Access denied"


class TestIfThenAsync:
    """Tests for if_then_async function."""

    @pytest.mark.asyncio
    async def test_should_handle_async_predicate_and_branches(self):
        """Should work with async predicate and branches."""
        async def is_positive_async(x):
            await asyncio.sleep(0.001)  # Simulate async work
            return x > 0
        
        async def double_async(x):
            await asyncio.sleep(0.001)
            return x * 2
        
        async def halve_async(x):
            await asyncio.sleep(0.001)
            return x / 2
        
        conditional = if_then_async(is_positive_async, double_async, halve_async)
        
        result_positive = await conditional(5)
        result_negative = await conditional(-4)
        
        assert result_positive == 10
        assert result_negative == -2.0

    @pytest.mark.asyncio
    async def test_should_handle_mixed_sync_async_functions(self):
        """Should work with mixed sync and async functions."""
        # Sync predicate, async branches
        is_even = lambda x: x % 2 == 0
        
        async def async_double(x):
            await asyncio.sleep(0.001)
            return x * 2
        
        def sync_triple(x):
            return x * 3
        
        conditional = if_then_async(is_even, async_double, sync_triple)
        
        result_even = await conditional(4)
        result_odd = await conditional(3)
        
        assert result_even == 8   # async branch: 4 * 2
        assert result_odd == 9    # sync branch: 3 * 3

    @pytest.mark.asyncio
    async def test_should_return_none_for_false_predicate_without_else_branch(self):
        """Should return None when async predicate is False and no else_branch."""
        async def is_positive_async(x):
            await asyncio.sleep(0.001)
            return x > 0
        
        async def double_async(x):
            await asyncio.sleep(0.001)
            return x * 2
        
        conditional = if_then_async(is_positive_async, double_async)
        result = await conditional(-5)
        
        assert result is None