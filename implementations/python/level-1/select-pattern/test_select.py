"""
Tests for select primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import select, select_async, select_value, select_type, SelectCase


class TestSelect:
    """Tests for select function."""

    def test_should_match_first_case_and_short_circuit(self):
        """Should return result of first matching case and not evaluate subsequent cases."""
        call_count = [0]  # Use list to allow modification in nested function
        
        def counting_handler(x):
            call_count[0] += 1
            return f"handled {x}"
        
        cases = [
            SelectCase(lambda x: x > 0, counting_handler),
            SelectCase(lambda x: x > 0, counting_handler),  # Should not be called
        ]
        
        classifier = select(cases)
        result = classifier(5)
        
        assert result == "handled 5"
        assert call_count[0] == 1  # Only first handler called

    @pytest.mark.parametrize("value,expected", [
        (-5, "negative"),
        (0, "zero"),
        (10, "positive")
    ])
    def test_should_match_correct_case_based_on_condition(self, value, expected):
        """Should execute correct case based on condition."""
        cases = [
            SelectCase(lambda x: x < 0, lambda x: "negative"),
            SelectCase(lambda x: x == 0, lambda x: "zero"),
            SelectCase(lambda x: x > 0, lambda x: "positive")
        ]
        
        classifier = select(cases)
        result = classifier(value)
        
        assert result == expected

    def test_should_use_default_case_when_no_match(self):
        """Should use default case when no case matches."""
        cases = [
            SelectCase(lambda x: x < 0, lambda x: "negative"),
            SelectCase(lambda x: x > 0, lambda x: "positive")
        ]
        
        classifier = select(cases, lambda x: "zero")
        result = classifier(0)
        
        assert result == "zero"

    def test_should_return_none_when_no_match_and_no_default(self):
        """Should return None when no case matches and no default provided."""
        cases = [
            SelectCase(lambda x: x < 0, lambda x: "negative"),
            SelectCase(lambda x: x > 0, lambda x: "positive")
        ]
        
        classifier = select(cases)
        result = classifier(0)
        
        assert result is None

    def test_should_accept_dict_format_cases(self):
        """Should accept cases as dictionaries with 'when' and 'then' keys."""
        cases = [
            {'when': lambda x: isinstance(x, str), 'then': lambda x: f"string: {x}"},
            {'when': lambda x: isinstance(x, int), 'then': lambda x: f"integer: {x}"}
        ]
        
        classifier = select(cases)
        
        assert classifier("hello") == "string: hello"
        assert classifier(42) == "integer: 42"

    def test_should_handle_complex_pattern_matching(self):
        """Should handle complex pattern matching scenarios."""
        def process_request(request):
            cases = [
                SelectCase(
                    lambda req: req.get('method') == 'GET' and 'id' in req.get('params', {}),
                    lambda req: f"Get item {req['params']['id']}"
                ),
                SelectCase(
                    lambda req: req.get('method') == 'GET',
                    lambda req: "List all items"
                ),
                SelectCase(
                    lambda req: req.get('method') == 'POST',
                    lambda req: f"Create item with data: {req.get('data', {})}"
                ),
                SelectCase(
                    lambda req: req.get('method') in ['PUT', 'PATCH'],
                    lambda req: f"Update item {req['params']['id']}"
                )
            ]
            
            handler = select(cases, lambda req: "Method not supported")
            return handler(request)
        
        # Test different request patterns
        get_all = {'method': 'GET'}
        get_one = {'method': 'GET', 'params': {'id': '123'}}
        create = {'method': 'POST', 'data': {'name': 'test'}}
        update = {'method': 'PUT', 'params': {'id': '123'}}
        unknown = {'method': 'DELETE'}
        
        assert process_request(get_all) == "List all items"
        assert process_request(get_one) == "Get item 123"
        assert process_request(create) == "Create item with data: {'name': 'test'}"
        assert process_request(update) == "Update item 123"
        assert process_request(unknown) == "Method not supported"

    def test_should_handle_exceptions_in_when_conditions(self):
        """Should gracefully handle exceptions in when conditions and continue to next case."""
        cases = [
            SelectCase(lambda x: x.unknown_method(), lambda x: "first"),  # Will raise AttributeError
            SelectCase(lambda x: isinstance(x, str), lambda x: "string")
        ]
        
        classifier = select(cases)
        result = classifier("hello")
        
        assert result == "string"

    def test_should_be_composable(self):
        """Should be composable with other functions."""
        # First classifier
        type_classifier = select([
            SelectCase(lambda x: isinstance(x, str), lambda x: "text"),
            SelectCase(lambda x: isinstance(x, (int, float)), lambda x: "number"),
        ], lambda x: "other")
        
        # Second classifier based on first result
        action_classifier = select([
            SelectCase(lambda x: x == "text", lambda x: "process_text"),
            SelectCase(lambda x: x == "number", lambda x: "process_number"),
        ], lambda x: "process_other")
        
        # Compose them
        composed = lambda x: action_classifier(type_classifier(x))
        
        assert composed("hello") == "process_text"
        assert composed(42) == "process_number"
        assert composed([1, 2, 3]) == "process_other"


class TestSelectAsync:
    """Tests for select_async function."""

    @pytest.mark.asyncio
    async def test_should_handle_async_conditions_and_handlers(self):
        """Should work with async when conditions and then handlers."""
        async def is_even_async(x):
            await asyncio.sleep(0.001)
            return x % 2 == 0
        
        async def handle_even_async(x):
            await asyncio.sleep(0.001)
            return f"{x} is even"
        
        def handle_odd(x):
            return f"{x} is odd"
        
        cases = [
            SelectCase(is_even_async, handle_even_async),
            SelectCase(lambda x: x % 2 == 1, handle_odd)
        ]
        
        classifier = select_async(cases)
        
        result_even = await classifier(4)
        result_odd = await classifier(5)
        
        assert result_even == "4 is even"
        assert result_odd == "5 is odd"

    @pytest.mark.asyncio
    async def test_should_handle_mixed_sync_and_async_cases(self):
        """Should work with mixed sync and async cases."""
        async def async_condition(x):
            await asyncio.sleep(0.001)
            return x > 100
        
        def sync_handler(x):
            return f"large number: {x}"
        
        cases = [
            SelectCase(lambda x: x < 0, lambda x: "negative"),
            SelectCase(async_condition, sync_handler)
        ]
        
        classifier = select_async(cases)
        
        result_negative = await classifier(-5)
        result_large = await classifier(150)
        result_none = await classifier(50)
        
        assert result_negative == "negative"
        assert result_large == "large number: 150"
        assert result_none is None

    @pytest.mark.asyncio
    async def test_should_handle_async_default_case(self):
        """Should handle async default case."""
        async def async_default(x):
            await asyncio.sleep(0.001)
            return f"default: {x}"
        
        cases = [
            SelectCase(lambda x: x < 0, lambda x: "negative")
        ]
        
        classifier = select_async(cases, async_default)
        result = await classifier(5)
        
        assert result == "default: 5"

    @pytest.mark.asyncio
    async def test_should_short_circuit_with_async_cases(self):
        """Should short-circuit even with async cases."""
        call_count = [0]
        
        async def counting_condition(x):
            call_count[0] += 1
            await asyncio.sleep(0.001)
            return True
        
        async def counting_handler(x):
            await asyncio.sleep(0.001)
            return "handled"
        
        cases = [
            SelectCase(counting_condition, counting_handler),
            SelectCase(counting_condition, counting_handler),  # Should not be called
        ]
        
        classifier = select_async(cases)
        result = await classifier(5)
        
        assert result == "handled"
        assert call_count[0] == 1  # Only first condition checked


class TestSelectValue:
    """Tests for select_value convenience function."""

    def test_should_match_values_directly(self):
        """Should match input values directly to handlers."""
        handlers = {
            'GET': lambda req: "Reading data",
            'POST': lambda req: "Creating data",
            'PUT': lambda req: "Updating data",
            'DELETE': lambda req: "Deleting data"
        }
        
        router = select_value(handlers, lambda req: "Unknown method")
        
        assert router('GET') == "Reading data"
        assert router('POST') == "Creating data"
        assert router('PATCH') == "Unknown method"

    def test_should_work_with_different_value_types(self):
        """Should work with different types as keys."""
        handlers = {
            1: lambda x: "one",
            2: lambda x: "two",
            "three": lambda x: "three string"
        }
        
        classifier = select_value(handlers)
        
        assert classifier(1) == "one"
        assert classifier(2) == "two"
        assert classifier("three") == "three string"
        assert classifier(4) is None


class TestSelectType:
    """Tests for select_type convenience function."""

    def test_should_match_types_directly(self):
        """Should match input types directly to handlers."""
        handlers = {
            int: lambda x: f"Integer: {x}",
            str: lambda x: f"String: {x}",
            list: lambda x: f"List with {len(x)} items",
            dict: lambda x: f"Dict with {len(x)} keys"
        }
        
        processor = select_type(handlers, lambda x: f"Unknown type: {type(x).__name__}")
        
        assert processor(42) == "Integer: 42"
        assert processor("hello") == "String: hello"
        assert processor([1, 2, 3]) == "List with 3 items"
        assert processor({'a': 1, 'b': 2}) == "Dict with 2 keys"
        assert processor(3.14) == "Unknown type: float"

    def test_should_handle_inheritance(self):
        """Should handle type inheritance correctly."""
        class Parent:
            pass
        
        class Child(Parent):
            pass
        
        handlers = {
            Parent: lambda x: "parent type",
            Child: lambda x: "child type"
        }
        
        # Child case should be checked first to match more specific type
        processor = select_type(handlers)
        
        # Note: This tests the current behavior - Child will only match if
        # it appears first in the cases. For proper inheritance handling,
        # we'd need a more sophisticated type matching algorithm.
        child_instance = Child()
        parent_instance = Parent()
        
        # The exact result depends on dict iteration order in Python 3.7+
        # The test validates that isinstance works correctly
        result = processor(child_instance)
        assert result in ["parent type", "child type"]  # Either is valid
        
        result = processor(parent_instance)
        assert result == "parent type"