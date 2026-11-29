"""
Comprehensive test suite for batch primitive.
"""

import pytest
import asyncio
from . import (
    batch, batch_by, batch_by_sync, take, take_while, skip, 
    chunk_by, windowed, batch_iter, batchBy
)


class TestBasicBatching:
    """Test core batching functionality."""
    
    def test_should_split_list_into_equal_batches(self):
        """Test splitting list into equal-sized batches."""
        result = batch([1, 2, 3, 4, 5, 6], 2)
        expected = [[1, 2], [3, 4], [5, 6]]
        assert result == expected
    
    def test_should_handle_remainder_in_last_batch(self):
        """Test handling remainder items in last batch."""
        result = batch([1, 2, 3, 4, 5], 2)
        expected = [[1, 2], [3, 4], [5]]
        assert result == expected
    
    def test_should_handle_batch_size_larger_than_list(self):
        """Test batch size larger than input list."""
        result = batch([1, 2, 3], 5)
        expected = [[1, 2, 3]]
        assert result == expected
    
    def test_should_handle_empty_list(self):
        """Test batching empty list."""
        result = batch([], 3)
        assert result == []
    
    def test_should_handle_single_item_list(self):
        """Test batching single item."""
        result = batch([42], 1)
        expected = [[42]]
        assert result == expected
    
    def test_should_raise_error_for_invalid_batch_size(self):
        """Test error handling for invalid batch sizes."""
        with pytest.raises(ValueError, match="batch_size must be greater than 0"):
            batch([1, 2, 3], 0)
        
        with pytest.raises(ValueError, match="batch_size must be greater than 0"):
            batch([1, 2, 3], -1)
    
    def test_should_work_with_strings(self):
        """Test batching with string sequences."""
        result = batch("abcdef", 3)
        expected = [['a', 'b', 'c'], ['d', 'e', 'f']]
        assert result == expected
    
    def test_should_work_with_mixed_types(self):
        """Test batching with mixed data types."""
        items = [1, 'a', [1, 2], {'x': 1}, None]
        result = batch(items, 2)
        expected = [[1, 'a'], [[1, 2], {'x': 1}], [None]]
        assert result == expected


class TestAsyncBatchProcessing:
    """Test async batch processing functionality."""
    
    @pytest.mark.asyncio
    async def test_should_process_batches_asynchronously(self):
        """Test basic async batch processing."""
        async def process_batch(batch_items):
            await asyncio.sleep(0.01)  # Simulate async work
            return sum(batch_items)
        
        result = await batch_by([1, 2, 3, 4, 5], 2, process_batch)
        expected = [3, 7, 5]  # [1+2, 3+4, 5]
        assert result == expected
    
    @pytest.mark.asyncio
    async def test_should_handle_empty_list_async(self):
        """Test async processing with empty input."""
        async def process_batch(batch_items):
            return len(batch_items)
        
        result = await batch_by([], 3, process_batch)
        assert result == []
    
    @pytest.mark.asyncio
    async def test_should_process_multiple_async_operations(self):
        """Async batches are worked on one at a time, in order (changed 24 Nov 2026: was concurrent)."""
        call_order = []
        
        async def process_batch(batch_items):
            call_order.append(batch_items[0])
            await asyncio.sleep(0.01)
            return f"batch-{batch_items[0]}"
        
        result = await batch_by([1, 2, 3, 4, 5, 6], 2, process_batch)
        expected = ["batch-1", "batch-3", "batch-5"]
        assert result == expected
        # One at a time, in order
        assert call_order == [1, 3, 5]
    
    @pytest.mark.asyncio 
    async def test_should_handle_async_exceptions(self):
        """Test error handling in async batch processing."""
        async def failing_processor(batch_items):
            if batch_items[0] == 3:
                raise ValueError("Test error")
            return sum(batch_items)
        
        with pytest.raises(ValueError, match="Test error"):
            await batch_by([1, 2, 3, 4], 2, failing_processor)
    
    @pytest.mark.asyncio
    async def test_should_handle_different_return_types(self):
        """Test async processing with different return types."""
        async def process_batch(batch_items):
            if isinstance(batch_items[0], int):
                return sum(batch_items)
            return ''.join(batch_items)
        
        result = await batch_by([1, 2, 'a', 'b'], 2, process_batch)
        expected = [3, 'ab']
        assert result == expected


class TestSyncBatchProcessing:
    """Test synchronous batch processing."""
    
    def test_should_process_batches_synchronously(self):
        """Test basic sync batch processing."""
        def process_batch(batch_items):
            return sum(batch_items)
        
        result = batch_by_sync([1, 2, 3, 4, 5], 2, process_batch)
        expected = [3, 7, 5]
        assert result == expected
    
    def test_should_handle_complex_sync_operations(self):
        """Test complex sync processing operations."""
        def process_batch(batch_items):
            return {
                'sum': sum(batch_items),
                'max': max(batch_items),
                'count': len(batch_items)
            }
        
        result = batch_by_sync([1, 5, 2, 8, 3], 2, process_batch)
        expected = [
            {'sum': 6, 'max': 5, 'count': 2},
            {'sum': 10, 'max': 8, 'count': 2}, 
            {'sum': 3, 'max': 3, 'count': 1}
        ]
        assert result == expected
    
    def test_should_handle_sync_exceptions(self):
        """Test error handling in sync batch processing."""
        def failing_processor(batch_items):
            if 0 in batch_items:
                raise ZeroDivisionError("Division by zero")
            return sum(batch_items)
        
        with pytest.raises(ZeroDivisionError):
            batch_by_sync([1, 2, 0, 4], 2, failing_processor)


class TestTakeOperations:
    """Test take functionality."""
    
    def test_should_take_first_n_items(self):
        """Test basic take operation."""
        result = take([1, 2, 3, 4, 5], 3)
        expected = [1, 2, 3]
        assert result == expected
    
    def test_should_take_all_items_when_n_exceeds_length(self):
        """Test take when n > length."""
        result = take([1, 2], 5)
        expected = [1, 2]
        assert result == expected
    
    def test_should_take_zero_items(self):
        """Test taking zero items."""
        result = take([1, 2, 3], 0)
        assert result == []
    
    def test_should_handle_empty_list_take(self):
        """Test take with empty input."""
        result = take([], 3)
        assert result == []
    
    def test_should_raise_error_for_negative_n(self):
        """Test error handling for negative n."""
        with pytest.raises(ValueError, match="n must be >= 0"):
            take([1, 2, 3], -1)
    
    def test_should_work_with_strings_take(self):
        """Test take with string sequences."""
        result = take("hello", 3)
        expected = ['h', 'e', 'l']
        assert result == expected
    
    def test_should_take_while_predicate_true(self):
        """Test take_while functionality."""
        result = take_while([1, 2, 3, 4, 1], lambda x: x < 4)
        expected = [1, 2, 3]
        assert result == expected
    
    def test_should_take_while_with_strings(self):
        """Test take_while with string predicates."""
        result = take_while(['a', 'b', 'A', 'c'], lambda x: x.islower())
        expected = ['a', 'b']
        assert result == expected
    
    def test_should_handle_empty_take_while(self):
        """Test take_while with empty input."""
        result = take_while([], lambda x: True)
        assert result == []


class TestSkipOperations:
    """Test skip functionality."""
    
    def test_should_skip_first_n_items(self):
        """Test basic skip operation."""
        result = skip([1, 2, 3, 4, 5], 2)
        expected = [3, 4, 5]
        assert result == expected
    
    def test_should_return_empty_when_skip_exceeds_length(self):
        """Test skip when n > length."""
        result = skip([1, 2], 5)
        assert result == []
    
    def test_should_skip_zero_items(self):
        """Test skipping zero items."""
        result = skip([1, 2, 3], 0)
        expected = [1, 2, 3]
        assert result == expected
    
    def test_should_handle_empty_list_skip(self):
        """Test skip with empty input."""
        result = skip([], 3)
        assert result == []
    
    def test_should_raise_error_for_negative_skip(self):
        """Test error handling for negative skip."""
        with pytest.raises(ValueError, match="n must be >= 0"):
            skip([1, 2, 3], -1)


class TestChunkingOperations:
    """Test chunking and grouping operations."""
    
    def test_should_chunk_by_key_function(self):
        """Test chunk_by with key function."""
        result = chunk_by([1, 1, 2, 2, 2, 3, 1], lambda x: x)
        expected = [[1, 1], [2, 2, 2], [3], [1]]
        assert result == expected
    
    def test_should_chunk_by_string_first_letter(self):
        """Test chunk_by with string grouping."""
        words = ['apple', 'ant', 'banana', 'berry', 'cat']
        result = chunk_by(words, lambda x: x[0])
        expected = [['apple', 'ant'], ['banana', 'berry'], ['cat']]
        assert result == expected
    
    def test_should_handle_empty_chunk_by(self):
        """Test chunk_by with empty input."""
        result = chunk_by([], lambda x: x)
        assert result == []
    
    def test_should_chunk_by_boolean_predicate(self):
        """Test chunk_by with boolean grouping."""
        result = chunk_by([1, 3, 5, 2, 4, 6, 7], lambda x: x % 2 == 0)
        expected = [[1, 3, 5], [2, 4, 6], [7]]
        assert result == expected


class TestWindowedOperations:
    """Test sliding window operations."""
    
    def test_should_create_sliding_windows(self):
        """Test basic sliding windows."""
        result = windowed([1, 2, 3, 4, 5], 3)
        expected = [[1, 2, 3], [2, 3, 4], [3, 4, 5]]
        assert result == expected
    
    def test_should_create_windows_with_step(self):
        """Test sliding windows with custom step."""
        result = windowed([1, 2, 3, 4, 5], 3, 2)
        expected = [[1, 2, 3], [3, 4, 5]]
        assert result == expected
    
    def test_should_handle_window_larger_than_sequence(self):
        """Test window size larger than input."""
        result = windowed([1, 2], 5)
        assert result == []
    
    def test_should_handle_empty_windowed(self):
        """Test windowed with empty input."""
        result = windowed([], 3)
        assert result == []
    
    def test_should_raise_error_for_invalid_window_params(self):
        """Test error handling for invalid window parameters."""
        with pytest.raises(ValueError, match="window_size must be > 0"):
            windowed([1, 2, 3], 0)
        
        with pytest.raises(ValueError, match="step must be > 0"):
            windowed([1, 2, 3], 2, 0)


class TestBatchIterator:
    """Test batch iterator functionality."""
    
    def test_should_create_batch_iterator(self):
        """Test basic batch iterator."""
        result = list(batch_iter([1, 2, 3, 4, 5], 2))
        expected = [[1, 2], [3, 4], [5]]
        assert result == expected
    
    def test_should_handle_empty_batch_iter(self):
        """Test batch iterator with empty input."""
        result = list(batch_iter([], 3))
        assert result == []
    
    def test_should_be_memory_efficient(self):
        """Test that batch iterator doesn't load everything at once."""
        def large_sequence():
            for i in range(1000):
                yield i
        
        # Should be able to process first batch without loading all items
        iterator = batch_iter(list(large_sequence()), 10)
        first_batch = next(iterator)
        assert first_batch == list(range(10))
    
    def test_should_raise_error_for_invalid_batch_iter_size(self):
        """Test error handling for batch iterator."""
        with pytest.raises(ValueError, match="batch_size must be greater than 0"):
            list(batch_iter([1, 2, 3], 0))


class TestEdgeCases:
    """Test edge cases and special scenarios."""
    
    def test_should_handle_very_large_batch_size(self):
        """Test with extremely large batch size."""
        items = list(range(10))
        result = batch(items, 1000000)
        expected = [list(range(10))]
        assert result == expected
    
    def test_should_handle_single_item_batches(self):
        """Test batching into single items."""
        result = batch([1, 2, 3, 4], 1)
        expected = [[1], [2], [3], [4]]
        assert result == expected
    
    def test_should_preserve_object_references(self):
        """Test that object references are preserved in batches."""
        class TestObject:
            def __init__(self, value):
                self.value = value
        
        obj1 = TestObject(1)
        obj2 = TestObject(2)
        objects = [obj1, obj2]
        
        result = batch(objects, 1)
        assert result[0][0] is obj1
        assert result[1][0] is obj2
    
    def test_should_handle_nested_sequences(self):
        """Test batching with nested data structures."""
        nested = [[1, 2], [3, 4], [5, 6], [7, 8]]
        result = batch(nested, 2)
        expected = [[[1, 2], [3, 4]], [[5, 6], [7, 8]]]
        assert result == expected
    
    def test_should_work_with_generators(self):
        """Test batching with generator input."""
        def number_generator():
            for i in range(1, 6):
                yield i
        
        # Convert generator to list first (as required by Sequence type)
        result = batch(list(number_generator()), 2)
        expected = [[1, 2], [3, 4], [5]]
        assert result == expected


class TestBackwardsCompatibility:
    """Test backwards compatibility features."""
    
    @pytest.mark.asyncio
    async def test_should_support_batchBy_alias(self):
        """Test that batchBy alias works for backwards compatibility."""
        async def process_batch(batch_items):
            return sum(batch_items)
        
        result = await batchBy([1, 2, 3, 4, 5], 2, process_batch)
        expected = [3, 7, 5]
        assert result == expected


@pytest.mark.parametrize("items,batch_size,expected", [
    ([1, 2, 3, 4, 5, 6], 3, [[1, 2, 3], [4, 5, 6]]),
    ([1, 2, 3, 4, 5], 3, [[1, 2, 3], [4, 5]]),
    ([1], 1, [[1]]),
    ([1, 2, 3], 10, [[1, 2, 3]]),
    ([], 5, []),
    ("hello", 2, [['h', 'e'], ['l', 'l'], ['o']]),
])
def test_parametrized_batch_operations(items, batch_size, expected):
    """Test batch operation with various inputs."""
    result = batch(items, batch_size)
    assert result == expected


@pytest.mark.parametrize("items,n,expected", [
    ([1, 2, 3, 4, 5], 3, [1, 2, 3]),
    ([1, 2], 5, [1, 2]),
    ([1, 2, 3], 0, []),
    ([], 3, []),
    ("hello", 2, ['h', 'e']),
])
def test_parametrized_take_operations(items, n, expected):
    """Test take operation with various inputs."""
    result = take(items, n)
    assert result == expected


@pytest.mark.parametrize("items,n,expected", [
    ([1, 2, 3, 4, 5], 2, [3, 4, 5]),
    ([1, 2], 5, []),
    ([1, 2, 3], 0, [1, 2, 3]),
    ([], 3, []),
])
def test_parametrized_skip_operations(items, n, expected):
    """Test skip operation with various inputs."""
    result = skip(items, n)
    assert result == expected


class TestPerformance:
    """Test performance characteristics."""
    
    def test_should_handle_large_datasets_efficiently(self):
        """Test performance with large datasets."""
        large_list = list(range(10000))
        result = batch(large_list, 1000)
        
        assert len(result) == 10
        assert all(len(batch_items) == 1000 for batch_items in result)
        assert result[0] == list(range(1000))
        assert result[-1] == list(range(9000, 10000))
    
    def test_should_not_modify_original_sequence(self):
        """Test that original sequence is not modified."""
        original = [1, 2, 3, 4, 5]
        result = batch(original, 2)
        
        # Modify the result
        result[0][0] = 999
        
        # Original should be unchanged
        assert original[0] == 1
    
    @pytest.mark.asyncio
    async def test_async_batch_processing_efficiency(self):
        """With concurrent=True batches overlap; by default they do not (changed 24 Nov 2026).
        Changed 29 Nov 2026: this timed the whole run (under 0.15 s), which failed once at 0.16 s with
        the machine busy. It now checks the overlap itself, which load cannot fake: with concurrent=True
        the second batch starts before the first ends, and by default after."""
        spans = []

        async def slow_process(batch_items):
            start = asyncio.get_running_loop().time()
            await asyncio.sleep(0.1)  # 100ms per batch
            spans.append((start, asyncio.get_running_loop().time()))
            return sum(batch_items)

        result = await batch_by([1, 2, 3, 4], 2, slow_process, concurrent=True)  # 2 batches
        assert result == [3, 7]
        (s1, e1), (s2, e2) = sorted(spans)
        assert s2 < e1  # overlapped

        spans.clear()
        result = await batch_by([1, 2, 3, 4], 2, slow_process)  # one at a time by default
        assert result == [3, 7]
        (s1, e1), (s2, e2) = sorted(spans)
        assert s2 >= e1  # one after the other

class TestProvedRules:
    """Rules proved in Lean (batch section of proofs/lean/Uncode/Level2.lean), about a model.
    These tests hold this code to them; they do not prove the code."""

    def test_chunks_join_back_and_have_the_right_sizes(self):
        for length in range(0, 41):
            items = list(range(length))
            for size in range(1, 46):
                cs = batch(items, size)
                assert [x for c in cs for x in c] == items            # batch_loses_nothing
                assert len(cs) == (length + size - 1) // size        # batch_number_of_chunks
                assert all(0 < len(c) <= size for c in cs)           # none empty, none too big
                assert all(len(c) == size for c in cs[:-1])          # batch_all_but_the_last_are_full
                if 0 < length <= size:
                    assert cs == [items]                             # batch_that_fits_is_one_chunk
                assert list(batch_iter(items, size)) == cs

    def test_take_is_the_start(self):
        items = [1, 2, 3, 4, 5]
        for n in range(0, 9):
            assert take(items, n) == items[:n] and len(take(items, n)) == min(n, len(items))

    def test_sync_work_stops_at_the_first_failure(self):
        for fail_at in range(5):
            called = []

            def work(chunk):
                called.append(chunk[0])
                if len(called) - 1 == fail_at:
                    raise ValueError("boom")
                return chunk

            with pytest.raises(ValueError):
                batch_by_sync(list(range(10)), 2, work)
            assert called == [2 * k for k in range(fail_at + 1)]     # batch_stops_at_the_first_failure

    @pytest.mark.asyncio
    async def test_async_work_stops_at_the_first_failure(self):
        for fail_at in range(5):
            called = []

            async def work(chunk):
                called.append(chunk[0])
                await asyncio.sleep(0)
                if len(called) - 1 == fail_at:
                    raise ValueError("boom")
                return chunk

            with pytest.raises(ValueError):
                await batch_by(list(range(10)), 2, work)
            await asyncio.sleep(0.01)
            assert called == [2 * k for k in range(fail_at + 1)]     # batch_stops_at_the_first_failure

    @pytest.mark.asyncio
    async def test_a_plain_function_is_accepted_by_batch_by(self):
        assert await batch_by([1, 2, 3], 2, lambda c: sum(c)) == [3, 3]

    @pytest.mark.asyncio
    async def test_results_are_in_chunk_order_even_when_later_chunks_finish_first(self):
        async def work(chunk):
            await asyncio.sleep(0.01 * (6 - chunk[0]))
            return chunk[0]

        assert await batch_by([1, 2, 3, 4, 5], 2, work) == [1, 3, 5]
