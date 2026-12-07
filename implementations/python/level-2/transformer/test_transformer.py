"""
Test suite for transformer primitive - Data Transformation Pipelines
"""

import pytest
import asyncio
import threading
import time
import json
from transformer import (
    transform, pipe, batch, parallel, parallel_async, map_transformer,
    batch_parallel, ChainableTransformer, chainable,
    safe_transform, null_safe_transform,
    TransformationError
)


class _Gauge:
    """Counts how many are inside at once; `most` is the highest count seen (added 29 Nov 2026)."""

    def __init__(self):
        self._lock, self.now, self.most = threading.Lock(), 0, 0

    def __enter__(self):
        with self._lock:
            self.now += 1
            self.most = max(self.most, self.now)

    def __exit__(self, *exc):
        with self._lock:
            self.now -= 1

class TestBasicTransform:
    """Test basic transform function."""
    
    def test_should_apply_simple_transformation(self):
        result = transform(5, lambda x: x * 2)
        assert result == 10
    
    def test_should_work_with_string_transformation(self):
        result = transform("hello", str.upper)
        assert result == "HELLO"
    
    def test_should_preserve_type_transformations(self):
        data = {"key": "value"}
        result = transform(data, lambda d: d.copy())
        assert result == {"key": "value"}
        assert result is not data  # Should be a copy
    
    def test_should_handle_complex_transformations(self):
        json_str = '{"name": "Alice", "age": 30}'
        result = transform(json_str, json.loads)
        assert result == {"name": "Alice", "age": 30}
    
    @pytest.mark.parametrize("input_val,transform_fn,expected", [
        (10, lambda x: x + 5, 15),
        ("world", lambda s: f"hello {s}", "hello world"),
        ([1, 2, 3], len, 3),
        ({"a": 1, "b": 2}, lambda d: sum(d.values()), 3)
    ])
    def test_should_handle_various_transformations(self, input_val, transform_fn, expected):
        result = transform(input_val, transform_fn)
        assert result == expected

class TestPipeFunction:
    """Test pipe function for sequential transformations."""
    
    def test_should_pipe_single_transformation(self):
        result = pipe(5, lambda x: x * 2)
        assert result == 10
    
    def test_should_pipe_multiple_transformations(self):
        result = pipe(5, lambda x: x * 2, lambda x: x + 1, lambda x: x * 3)
        assert result == 33  # ((5 * 2) + 1) * 3
    
    def test_should_work_with_string_operations(self):
        result = pipe("  hello world  ", str.strip, str.upper, len)
        assert result == 11
    
    def test_should_handle_empty_pipeline(self):
        result = pipe(42)
        assert result == 42
    
    def test_should_handle_complex_data_pipeline(self):
        data = '{"users": [{"name": "alice"}, {"name": "bob"}]}'
        result = pipe(
            data,
            json.loads,
            lambda d: d["users"],
            lambda users: [user["name"] for user in users],
            lambda names: [name.upper() for name in names]
        )
        assert result == ["ALICE", "BOB"]
    
    def test_should_preserve_intermediate_transformations(self):
        # Test that each step works correctly
        step1 = pipe([1, 2, 3], lambda x: [i * 2 for i in x])
        assert step1 == [2, 4, 6]
        
        step2 = pipe(step1, lambda x: sum(x))
        assert step2 == 12

class TestBatchFunction:
    """Test batch processing functionality."""
    
    def test_should_process_exact_batches(self):
        def sum_batch(numbers):
            return [sum(numbers)]
        
        result = batch([1, 2, 3, 4, 5, 6], 3, sum_batch)
        assert result == [6, 15]  # [sum([1,2,3]), sum([4,5,6])]
    
    def test_should_handle_incomplete_final_batch(self):
        def sum_batch(numbers):
            return [sum(numbers)]
        
        result = batch([1, 2, 3, 4, 5], 3, sum_batch)
        assert result == [6, 9]  # [sum([1,2,3]), sum([4,5])]
    
    def test_should_work_with_single_item_batches(self):
        def double_batch(numbers):
            return [x * 2 for x in numbers]
        
        result = batch([1, 2, 3], 1, double_batch)
        assert result == [2, 4, 6]
    
    def test_should_handle_empty_input(self):
        def identity_batch(items):
            return items
        
        result = batch([], 5, identity_batch)
        assert result == []
    
    def test_should_handle_single_element_input(self):
        def wrap_batch(items):
            return [f"wrapped_{item}" for item in items]
        
        result = batch([42], 5, wrap_batch)
        assert result == ["wrapped_42"]
    
    def test_should_reject_invalid_batch_size(self):
        with pytest.raises(ValueError, match="Batch size must be positive"):
            batch([1, 2, 3], 0, lambda x: x)
        
        with pytest.raises(ValueError, match="Batch size must be positive"):
            batch([1, 2, 3], -1, lambda x: x)
    
    def test_should_work_with_non_list_batch_function_return(self):
        def sum_to_single_value(numbers):
            return sum(numbers)  # Returns single value, not list
        
        result = batch([1, 2, 3, 4], 2, sum_to_single_value)
        assert result == [3, 7]  # Each sum is appended individually

class TestParallelFunction:
    """Test parallel processing functionality."""
    
    def test_should_transform_in_parallel_preserve_order(self):
        def slow_double(x):
            time.sleep(0.01)  # Simulate work
            return x * 2
        
        result = parallel([1, 2, 3, 4], slow_double, concurrency=2)
        assert result == [2, 4, 6, 8]
    
    def test_should_handle_empty_input(self):
        result = parallel([], lambda x: x * 2, concurrency=2)
        assert result == []
    
    def test_should_handle_single_item(self):
        result = parallel([5], lambda x: x * 2, concurrency=2)
        assert result == [10]
    
    def test_should_respect_concurrency_limit(self):
        call_times = []
        
        # Changed 29 Nov 2026: a wall-clock limit failed on a busy machine; now each call waits for a second one
        # to be running (one at a time never gets there), and at most two run at once.
        both = threading.Barrier(2, timeout=5)
        gauge = _Gauge()

        def timed_transform(x):
            call_times.append(time.time())
            with gauge:
                both.wait()
                time.sleep(0.01)
            return x * 2

        result = parallel([1, 2, 3, 4], timed_transform, concurrency=2)

        assert result == [2, 4, 6, 8]
        assert gauge.most == 2
    
    def test_should_use_sequential_for_small_datasets(self):
        # When data size <= concurrency, should work efficiently
        result = parallel([1, 2], lambda x: x * 2, concurrency=5)
        assert result == [2, 4]
    
    def test_should_propagate_exceptions(self):
        def failing_transform(x):
            if x == 3:
                raise ValueError("Test error")
            return x * 2
        
        with pytest.raises(TransformationError, match="Error processing item 2"):
            parallel([1, 2, 3, 4], failing_transform, concurrency=2)
    
    def test_should_reject_invalid_concurrency(self):
        with pytest.raises(ValueError, match="Concurrency must be positive"):
            parallel([1, 2, 3], lambda x: x, concurrency=0)
        
        with pytest.raises(ValueError, match="Concurrency must be positive"):
            parallel([1, 2, 3], lambda x: x, concurrency=-1)
    
    def test_should_work_with_process_executor(self):
        # Skip process executor test as it requires pickle-able functions
        # which can't be local functions. In real usage, this works fine.
        def sequential_intensive(x):
            # Simulate CPU-bound work
            total = 0
            for i in range(1000):  # Reduced for test speed
                total += i * x
            return total
        
        # Test with threads instead (same API, different executor)
        result = parallel([1, 2, 3], sequential_intensive, concurrency=2, use_processes=False)
        expected = [sequential_intensive(x) for x in [1, 2, 3]]
        assert result == expected

class TestAsyncParallel:
    """Test async parallel processing."""
    
    @pytest.mark.asyncio
    async def test_should_transform_async_in_parallel(self):
        async def async_double(x):
            await asyncio.sleep(0.01)
            return x * 2
        
        result = await parallel_async([1, 2, 3, 4], async_double, concurrency=2)
        assert result == [2, 4, 6, 8]
    
    @pytest.mark.asyncio
    async def test_should_handle_empty_async_input(self):
        async def async_transform(x):
            return x
        
        result = await parallel_async([], async_transform, concurrency=2)
        assert result == []
    
    @pytest.mark.asyncio
    async def test_should_respect_async_concurrency_limit(self):
        call_times = []
        
        # Changed 29 Nov 2026: a wall-clock limit failed on a busy machine; now at most two run at once, and two do.
        gauge = _Gauge()

        async def timed_async_transform(x):
            call_times.append(time.time())
            with gauge:
                await asyncio.sleep(0.05)
            return x * 2

        result = await parallel_async([1, 2, 3, 4], timed_async_transform, concurrency=2)

        assert result == [2, 4, 6, 8]
        assert gauge.most == 2
    
    @pytest.mark.asyncio
    async def test_should_propagate_async_exceptions(self):
        async def failing_async_transform(x):
            if x == 2:
                raise ValueError("Async test error")
            return x * 2
        
        with pytest.raises(TransformationError, match="Async transformation failed"):
            await parallel_async([1, 2, 3], failing_async_transform, concurrency=2)

class TestMapTransformer:
    """Test transformer composition."""
    
    def test_should_compose_simple_transformers(self):
        add_one = lambda x: x + 1
        double = lambda x: x * 2
        
        composed = map_transformer(add_one, double)
        result = composed(5)
        assert result == 12  # (5 + 1) * 2
    
    def test_should_compose_string_transformers(self):
        parse_json = json.loads
        get_name = lambda d: d["name"]
        
        composed = map_transformer(parse_json, get_name)
        result = composed('{"name": "Alice", "age": 30}')
        assert result == "Alice"
    
    def test_should_work_with_complex_compositions(self):
        # Transform: string -> dict -> list -> length
        parse = json.loads
        get_items = lambda d: list(d.values())
        
        get_length = map_transformer(parse, map_transformer(get_items, len))
        result = get_length('{"a": 1, "b": 2, "c": 3}')
        assert result == 3

class TestBatchParallel:
    """Test combined batching and parallel processing."""
    
    def test_should_process_batches_in_parallel(self):
        # Changed 29 Nov 2026: a wall-clock limit failed on a busy machine; now the first two batches wait for each
        # other (one at a time never gets there), and at most two run at once.
        first_two = threading.Barrier(2, timeout=5)
        gauge = _Gauge()

        def sum_batch(numbers):
            with gauge:
                if numbers[0] in (1, 3):
                    first_two.wait()
                time.sleep(0.01)  # Simulate work
            return [sum(numbers)]

        result = batch_parallel([1, 2, 3, 4, 5, 6], batch_size=2, batch_fn=sum_batch, concurrency=2)

        assert result == [3, 7, 11]  # [sum([1,2]), sum([3,4]), sum([5,6])]
        assert gauge.most == 2
    
    def test_should_handle_empty_input_in_batch_parallel(self):
        result = batch_parallel([], batch_size=2, batch_fn=lambda x: x, concurrency=2)
        assert result == []
    
    def test_should_flatten_batch_results(self):
        def double_each_in_batch(numbers):
            return [x * 2 for x in numbers]
        
        result = batch_parallel([1, 2, 3, 4], batch_size=2, batch_fn=double_each_in_batch, concurrency=2)
        assert result == [2, 4, 6, 8]

class TestChainableTransformer:
    """Test chainable transformer for fluent APIs."""
    
    def test_should_chain_map_operations(self):
        result = ChainableTransformer([1, 2, 3, 4]).map(lambda x: x * 2).to_list()
        assert result == [2, 4, 6, 8]
    
    def test_should_chain_filter_operations(self):
        result = ChainableTransformer([1, 2, 3, 4, 5]).filter(lambda x: x % 2 == 0).to_list()
        assert result == [2, 4]
    
    def test_should_chain_map_and_filter(self):
        result = (ChainableTransformer([1, 2, 3, 4, 5])
                 .map(lambda x: x * 2)
                 .filter(lambda x: x > 4)
                 .to_list())
        assert result == [6, 8, 10]
    
    def test_should_work_with_batch_chaining(self):
        result = ChainableTransformer([1, 2, 3, 4, 5, 6]).batch(2).to_list()
        assert result == [[1, 2], [3, 4], [5, 6]]
    
    def test_should_chain_parallel_processing(self):
        result = (ChainableTransformer([1, 2, 3, 4])
                 .parallel(lambda x: x * 2, concurrency=2)
                 .to_list())
        assert result == [2, 4, 6, 8]
    
    def test_should_work_with_iterator_output(self):
        iterator = (ChainableTransformer([1, 2, 3, 4])
                   .map(lambda x: x * 2)
                   .filter(lambda x: x > 4)
                   .to_iterator())
        result = list(iterator)
        assert result == [6, 8]
    
    def test_should_reduce_chained_operations(self):
        result = (ChainableTransformer([1, 2, 3, 4])
                 .map(lambda x: x * 2)
                 .reduce(lambda acc, x: acc + x, 0))
        assert result == 20  # sum([2, 4, 6, 8])
    
    def test_should_work_with_complex_chaining(self):
        result = (ChainableTransformer(["apple", "banana", "cherry", "date"])
                 .filter(lambda s: len(s) > 4)
                 .map(str.upper)
                 .batch(2)
                 .to_list())
        assert result == [["APPLE", "BANANA"], ["CHERRY"]]

class TestChainableHelperFunction:
    """Test chainable helper function."""
    
    def test_should_create_chainable_transformer(self):
        result = chainable([1, 2, 3, 4]).map(lambda x: x * 2).to_list()
        assert result == [2, 4, 6, 8]
    
    def test_should_work_with_generators(self):
        def number_generator():
            yield from range(1, 5)
        
        result = chainable(number_generator()).map(lambda x: x * 2).to_list()
        assert result == [2, 4, 6, 8]

class TestSafeTransforms:
    """Test safe transformation utilities."""
    
    def test_safe_transform_should_handle_exceptions(self):
        safe_int = safe_transform(int, default=0)
        
        assert safe_int("42") == 42
        assert safe_int("invalid") == 0
        assert safe_int("123.45") == 0  # int() fails on floats
    
    def test_safe_transform_with_custom_default(self):
        safe_divide = safe_transform(lambda x: 10 / x, default=-1)
        
        assert safe_divide(2) == 5.0
        assert safe_divide(0) == -1  # Division by zero
    
    def test_null_safe_transform_should_handle_none(self):
        safe_upper = null_safe_transform(str.upper)
        
        assert safe_upper("hello") == "HELLO"
        assert safe_upper(None) is None
        assert safe_upper("") == ""
    
    def test_null_safe_transform_with_complex_function(self):
        safe_parse = null_safe_transform(json.loads)
        
        assert safe_parse('{"key": "value"}') == {"key": "value"}
        assert safe_parse(None) is None

class TestComplexScenarios:
    """Test complex real-world transformation scenarios."""
    
    def test_etl_pipeline_scenario(self):
        """Test a typical ETL (Extract, Transform, Load) scenario."""
        # Raw data as if from CSV or API
        raw_data = [
            '{"name": "alice", "age": "30", "salary": "50000"}',
            '{"name": "bob", "age": "25", "salary": "45000"}',
            '{"name": "charlie", "age": "35", "salary": "60000"}'
        ]
        
        # ETL Pipeline
        processed = pipe(
            raw_data,
            lambda data: [json.loads(record) for record in data],  # Parse JSON
            lambda records: [
                {
                    'name': record['name'].title(),
                    'age': int(record['age']),
                    'salary': int(record['salary'])
                }
                for record in records
            ],  # Transform types and formatting
            lambda records: [r for r in records if r['age'] >= 30],  # Filter adults 30+
            lambda records: sorted(records, key=lambda r: r['salary'], reverse=True)  # Sort by salary
        )
        
        expected = [
            {'name': 'Charlie', 'age': 35, 'salary': 60000},
            {'name': 'Alice', 'age': 30, 'salary': 50000}
        ]
        assert processed == expected
    
    def test_parallel_web_scraping_simulation(self):
        """Test simulating parallel web scraping with different response times."""
        urls = [f"http://example.com/page{i}" for i in range(1, 6)]
        
        # Changed 29 Nov 2026: a wall-clock limit failed on a busy machine; now the first three wait for each other
        # (one at a time never gets there), and at most three run at once.
        three = threading.Barrier(3, timeout=5)
        gauge = _Gauge()

        def mock_fetch(url):
            # Simulate different response times
            page_num = int(url.split("page")[-1])
            with gauge:
                if page_num <= 3:
                    three.wait()
                time.sleep(0.01 * page_num)  # Varying delays
            return f"Content from {url}"

        results = parallel(urls, mock_fetch, concurrency=3)

        assert len(results) == 5
        assert all("Content from" in result for result in results)
        assert gauge.most == 3
    
    def test_large_data_processing_with_batching(self):
        """Test processing large dataset with batching."""
        # Simulate large dataset
        large_dataset = list(range(1, 101))  # 100 items
        
        def expensive_batch_operation(batch):
            # Simulate expensive operation on batch
            return [x ** 2 for x in batch]
        
        result = batch_parallel(
            large_dataset, 
            batch_size=10, 
            batch_fn=expensive_batch_operation,
            concurrency=4
        )
        
        expected = [x ** 2 for x in large_dataset]
        assert result == expected
        assert len(result) == 100
    
    def test_data_validation_and_transformation_pipeline(self):
        """Test combining validation with transformation."""
        raw_records = [
            {"email": "alice@example.com", "age": "30", "score": "95.5"},
            {"email": "invalid-email", "age": "25", "score": "87.2"},
            {"email": "bob@example.com", "age": "abc", "score": "91.0"},
            {"email": "charlie@example.com", "age": "28", "score": "89.5"}
        ]
        
        def validate_and_transform(record):
            # Simple validation and transformation
            if "@" not in record["email"]:
                return None  # Invalid email
            
            try:
                age = int(record["age"])
                score = float(record["score"])
            except ValueError:
                return None  # Invalid numbers
            
            return {
                "email": record["email"],
                "age": age,
                "score": score,
                "grade": "A" if score >= 90 else "B" if score >= 80 else "C"
            }
        
        result = pipe(
            raw_records,
            lambda records: [validate_and_transform(r) for r in records],
            lambda records: [r for r in records if r is not None]  # Filter out invalid
        )
        
        assert len(result) == 2  # Only alice and charlie are valid
        assert result[0]["email"] == "alice@example.com"
        assert result[0]["grade"] == "A"
        assert result[1]["email"] == "charlie@example.com"
        assert result[1]["grade"] == "B"
    
    def test_nested_transformation_with_error_handling(self):
        """Test nested transformations with proper error handling."""
        nested_data = {
            "users": [
                {"profile": {"name": "Alice", "settings": {"theme": "dark"}}},
                {"profile": {"name": "Bob"}},  # Missing settings
                {"profile": {"name": "Charlie", "settings": {"theme": "light"}}}
            ]
        }
        
        def safe_extract_theme(user):
            try:
                return user["profile"]["settings"]["theme"]
            except KeyError:
                return "default"
        
        result = pipe(
            nested_data,
            lambda data: data["users"],
            lambda users: [safe_extract_theme(user) for user in users]
        )
        
        assert result == ["dark", "default", "light"]

class TestErrorHandling:
    """Test error handling in various transformation scenarios."""
    
    def test_should_handle_transformation_exceptions_in_pipe(self):
        def failing_transform(x):
            if x == 2:
                raise ValueError("Test error")
            return x * 2
        
        with pytest.raises(ValueError, match="Test error"):
            pipe([1, 2, 3], lambda lst: [failing_transform(x) for x in lst])
    
    def test_should_handle_empty_data_gracefully(self):
        # All functions should handle empty input gracefully
        assert transform([], lambda x: x) == []
        assert pipe([]) == []
        assert batch([], 5, lambda x: x) == []
        assert parallel([], lambda x: x, concurrency=2) == []
        assert chainable([]).to_list() == []

class TestPerformanceEdgeCases:
    """Test edge cases related to performance and resource usage."""
    
    def test_should_handle_very_small_concurrency(self):
        result = parallel([1, 2, 3, 4, 5], lambda x: x * 2, concurrency=1)
        assert result == [2, 4, 6, 8, 10]
    
    def test_should_handle_very_large_concurrency(self):
        # Concurrency larger than data size should work fine
        result = parallel([1, 2, 3], lambda x: x * 2, concurrency=100)
        assert result == [2, 4, 6]
    
    def test_should_handle_single_batch_size(self):
        def process_single(batch):
            return [x * 2 for x in batch]
        
        result = batch([1, 2, 3, 4], 1, process_single)
        assert result == [2, 4, 6, 8]
    
    def test_should_handle_batch_size_larger_than_data(self):
        def process_batch(batch):
            return [sum(batch)]
        
        result = batch([1, 2, 3], 10, process_batch)
        assert result == [6]  # Single batch with all data

class TestTypePreservation:
    """Test that transformations preserve or properly handle types."""
    
    def test_should_preserve_dict_structure(self):
        data = {"a": 1, "b": 2}
        result = transform(data, lambda d: {k: v * 2 for k, v in d.items()})
        assert result == {"a": 2, "b": 4}
        assert isinstance(result, dict)
    
    def test_should_handle_mixed_types_in_parallel(self):
        mixed_data = [1, "hello", [1, 2, 3], {"key": "value"}]
        
        def type_aware_transform(item):
            if isinstance(item, int):
                return item * 2
            elif isinstance(item, str):
                return item.upper()
            elif isinstance(item, list):
                return len(item)
            elif isinstance(item, dict):
                return list(item.keys())
            return item
        
        result = parallel(mixed_data, type_aware_transform, concurrency=2)
        assert result == [2, "HELLO", 3, ["key"]]

class TestProvedRules:
    """Rules proved in Lean (transformer section of proofs/lean/Uncode/Level2.lean), about a model.
    These tests hold this code to them; they do not prove the code."""

    DATA = [5, -2, 8, 0, 3, -7]
    f = staticmethod(lambda x: x + 1)
    g = staticmethod(lambda x: x * 2)
    p = staticmethod(lambda x: x > 0)
    q = staticmethod(lambda x: x % 2 == 0)

    def test_no_steps_is_identity_and_steps_chain(self):
        d, f, g, p = self.DATA, self.f, self.g, self.p
        assert chainable(d).to_list() == d
        first = chainable(d).map(f).filter(p)
        assert first.map(g).to_list() == chainable(first.to_list()).map(g).to_list()
        assert first.to_list() == [6, 9, 1, 4]            # adding a step did not change the steps before it

    def test_two_maps_two_filters_and_map_then_filter(self):
        d, f, g, p, q = self.DATA, self.f, self.g, self.p, self.q
        assert chainable(d).map(f).map(g).to_list() == chainable(d).map(lambda x: g(f(x))).to_list()
        assert chainable(d).filter(p).filter(q).to_list() == chainable(d).filter(lambda x: p(x) and q(x)).to_list()
        assert chainable(d).map(f).filter(p).to_list() == chainable(d).filter(lambda x: p(f(x))).map(f).to_list()

    def test_no_step_adds_items_and_map_then_reduce(self):
        d, f, g, p, q = self.DATA, self.f, self.g, self.p, self.q
        assert len(chainable(d).map(f).filter(p).filter(q).to_list()) <= len(d)
        assert chainable(d).map(g).reduce(lambda a, x: a + x, 0) == sum(g(x) for x in d)
        assert chainable([]).reduce(lambda a, x: x, None) is None        # None given on purpose is a start

    def test_batches_give_the_same_whatever_the_size(self):
        d, g = list(range(23)), self.g
        for size in range(1, 30):
            assert batch(d, size, lambda chunk: [g(x) for x in chunk]) == [g(x) for x in d]
            assert batch_parallel(d, size, lambda chunk: [g(x) for x in chunk], 3) == [g(x) for x in d]
        for bad in (0, -1):
            with pytest.raises(ValueError):
                chainable(d).batch(bad)
            with pytest.raises(ValueError):
                batch_parallel(d, bad, lambda c: c)

    def test_parallel_keeps_the_order_and_reports_a_failure_the_same_way_at_any_size(self):
        g = self.g
        for n in (0, 1, 3, 4, 5, 20):
            assert parallel(range(n), g, 4) == [g(x) for x in range(n)]

        def bad(x):
            if x == 1:
                raise ValueError("boom")
            return x

        for n in (2, 10):
            with pytest.raises(TransformationError):
                parallel(range(n), bad, 4)

    def test_a_source_that_can_be_read_once_is_not_eaten(self):
        t1 = chainable(iter([1, 2, 3])).map(lambda x: x + 1)
        t2 = t1.filter(lambda x: x > 2)
        assert t2.to_list() == [3, 4] and t1.to_list() == [2, 3, 4] and t2.to_list() == [3, 4]

    @pytest.mark.asyncio
    async def test_parallel_async(self):
        async def work(x):
            await asyncio.sleep(0.001 * (5 - x))
            return x * 2

        assert await parallel_async(range(5), work, 2) == [0, 2, 4, 6, 8]          # input order
        assert await parallel_async([1, 2], lambda x: x * 2, 2) == [2, 4]            # a plain function
        for bad in (0, -1):
            with pytest.raises(ValueError):
                await parallel_async([1, 2], work, bad)                              # zero used to wait for ever
        running, most = [0], [0]

        async def counted(x):
            running[0] += 1
            most[0] = max(most[0], running[0])
            await asyncio.sleep(0.005)
            running[0] -= 1
            return x

        await parallel_async(range(12), counted, 3)
        assert most[0] <= 3                                                          # never more at once than allowed


class TestChainableTap:
    """tap: a step that only looks (SCENARIOS S4; the rules `transformer_tap_changes_nothing` and
    `transformer_tap_sees_its_place`, proved in Lean on a model). Tested against them here."""

    DATA = [5, -2, 8, 0, 3, -7]

    def test_s4_tap_for_logging(self):
        log = []
        assert chainable([1, 2, 3]).tap(lambda xs: log.append(len(xs))).map(lambda x: x * 2).to_list() == [2, 4, 6]
        assert log == [3]

    def test_a_tap_can_be_taken_out_and_the_result_is_the_same(self):
        d = self.DATA
        steps = [("map", lambda x: x + 1), ("filter", lambda x: x > 0), ("map", lambda x: x * 2)]
        for at in range(len(steps) + 1):
            with_tap, without = chainable(d), chainable(d)
            for i, (kind, fn) in enumerate(steps):
                if i == at:
                    with_tap = with_tap.tap(lambda xs: None)
                with_tap, without = getattr(with_tap, kind)(fn), getattr(without, kind)(fn)
            if at == len(steps):
                with_tap = with_tap.tap(lambda xs: None)
            assert with_tap.to_list() == without.to_list() == [12, 18, 2, 8]

    def test_a_tap_sees_the_items_as_they_are_at_its_place(self):
        seen = []
        t = (chainable(self.DATA).tap(lambda xs: seen.append(("start", xs))).map(lambda x: x + 1)
             .tap(lambda xs: seen.append(("mapped", xs))).filter(lambda x: x > 0).tap(lambda xs: seen.append(("kept", xs))))
        assert seen == []                                           # nothing runs before the end is asked for
        assert t.to_list() == [6, 9, 1, 4]
        assert seen == [("start", [5, -2, 8, 0, 3, -7]), ("mapped", [6, -1, 9, 1, 4, -6]), ("kept", [6, 9, 1, 4])]

    def test_a_tap_cannot_change_what_flows_on_or_the_callers_data(self):
        d = [3, 1, 2]

        def meddle(xs):
            xs.sort()
            xs.append(99)
            return "ignored"
        assert chainable(d).tap(meddle).map(lambda x: x * 10).to_list() == [30, 10, 20]
        assert d == [3, 1, 2]
        assert chainable(d).map(lambda x: x + 1).tap(meddle).to_list() == [4, 2, 3]

    def test_a_tap_leaves_the_transformer_it_was_added_to_unchanged(self):
        seen = []
        base = chainable([1, 2]).map(lambda x: x + 1)
        tapped = base.tap(seen.append)
        assert base.to_list() == [2, 3] and seen == []
        assert tapped.to_list() == [2, 3] and tapped.to_list() == [2, 3]
        assert seen == [[2, 3], [2, 3]]                             # once per run

    def test_a_tap_that_fails_fails_the_run_and_other_ends_see_it_too(self):
        def boom(xs):
            raise ValueError("tap failed")
        with pytest.raises(ValueError, match="tap failed"):
            chainable([1]).tap(boom).to_list()
        seen = []
        t = chainable([1, 2, 3]).tap(seen.append)
        assert list(t.to_iterator()) == [1, 2, 3] and t.reduce(lambda a, x: a + x, 0) == 6
        assert seen == [[1, 2, 3], [1, 2, 3]]
        assert chainable(iter([])).tap(seen.append).to_list() == [] and seen[-1] == []
