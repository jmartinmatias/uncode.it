"""
Test suite for stream primitive - Lazy Infinite Sequences
"""

import pytest
from typing import List
from stream import (
    Stream, stream, take, repeat, range_stream, from_iterable,
    fibonacci, primes, concat, iterate,
    map_stream, filter_stream
)

class TestBasicStreamOperations:
    """Test basic stream creation and consumption."""
    
    def test_should_create_simple_incrementing_stream(self):
        s = stream(1, lambda x: x + 1)
        result = s.take(5)
        assert result == [1, 2, 3, 4, 5]
    
    def test_should_create_stream_with_custom_function(self):
        s = stream(2, lambda x: x * 2)
        result = s.take(5)
        assert result == [2, 4, 8, 16, 32]
    
    def test_should_work_with_string_progression(self):
        s = stream('a', lambda c: chr(ord(c) + 1))
        result = s.take(5)
        assert result == ['a', 'b', 'c', 'd', 'e']
    
    def test_should_work_with_take_function(self):
        s = stream(1, lambda x: x + 1)
        result = take(s, 3)
        assert result == [1, 2, 3]
    
    def test_should_handle_zero_take(self):
        s = stream(1, lambda x: x + 1)
        result = s.take(0)
        assert result == []
    
    def test_should_handle_single_element_take(self):
        s = stream(42, lambda x: x + 1)
        result = s.take(1)
        assert result == [42]

class TestLazyEvaluation:
    """Test that streams are evaluated lazily."""
    
    def test_should_not_compute_values_until_consumed(self):
        # This test verifies lazy evaluation by tracking calls
        call_count = 0
        
        def tracked_increment(x):
            nonlocal call_count
            call_count += 1
            return x + 1
        
        # Creating stream should not trigger any calls
        s = stream(1, tracked_increment)
        assert call_count == 0
        
        # Taking elements should trigger exactly that many calls
        s.take(3)
        assert call_count == 2  # 2 calls for transitions: 1->2, 2->3
    
    def test_should_recompute_on_multiple_iterations(self):
        call_count = 0
        
        def tracked_double(x):
            nonlocal call_count
            call_count += 1
            return x * 2
        
        s = stream(1, tracked_double)
        
        # First consumption
        s.take(2)
        first_count = call_count
        
        # Second consumption should recompute
        s.take(2)
        assert call_count == first_count * 2  # Should double the calls
    
    def test_should_handle_infinite_stream_without_hanging(self):
        # This should not hang even though it's infinite
        s = stream(1, lambda x: x + 1)
        
        # Taking a reasonable number should work fine
        result = s.take(1000)
        assert len(result) == 1000
        assert result[0] == 1
        assert result[-1] == 1000

class TestStreamMapping:
    """Test stream mapping operations."""
    
    def test_should_map_values_lazily(self):
        s = stream(1, lambda x: x + 1)
        doubled = s.map(lambda x: x * 2)
        result = doubled.take(5)
        assert result == [2, 4, 6, 8, 10]
    
    def test_should_chain_multiple_maps(self):
        s = stream(1, lambda x: x + 1)
        transformed = s.map(lambda x: x * 2).map(lambda x: x + 1)
        result = transformed.take(4)
        assert result == [3, 5, 7, 9]  # (1*2)+1, (2*2)+1, (3*2)+1, (4*2)+1
    
    def test_should_map_with_different_types(self):
        s = stream(1, lambda x: x + 1)
        stringified = s.map(str)
        result = stringified.take(3)
        assert result == ['1', '2', '3']
    
    def test_should_work_with_functional_map(self):
        s = stream(5, lambda x: x + 2)
        doubled = map_stream(lambda x: x * 2, s)
        result = doubled.take(3)
        assert result == [10, 14, 18]  # 5*2, 7*2, 9*2

class TestStreamFiltering:
    """Test stream filtering operations."""
    
    def test_should_filter_even_numbers(self):
        s = stream(1, lambda x: x + 1)
        evens = s.filter(lambda x: x % 2 == 0)
        result = evens.take(4)
        assert result == [2, 4, 6, 8]
    
    def test_should_filter_with_complex_predicate(self):
        s = stream(1, lambda x: x + 1)
        divisible_by_3 = s.filter(lambda x: x % 3 == 0)
        result = divisible_by_3.take(3)
        assert result == [3, 6, 9]
    
    def test_should_combine_filter_and_map(self):
        s = stream(1, lambda x: x + 1)
        even_doubled = s.filter(lambda x: x % 2 == 0).map(lambda x: x * 2)
        result = even_doubled.take(3)
        assert result == [4, 8, 12]  # 2*2, 4*2, 6*2
    
    def test_should_work_with_functional_filter(self):
        s = stream(1, lambda x: x + 1)
        odds = filter_stream(lambda x: x % 2 == 1, s)
        result = odds.take(4)
        assert result == [1, 3, 5, 7]

class TestRepeatStream:
    """Test repeat functionality."""
    
    def test_should_repeat_single_value(self):
        s = repeat(42)
        result = s.take(5)
        assert result == [42, 42, 42, 42, 42]
    
    def test_should_repeat_string(self):
        s = repeat("hello")
        result = s.take(3)
        assert result == ["hello", "hello", "hello"]
    
    def test_should_repeat_complex_object(self):
        obj = {"key": "value"}
        s = repeat(obj)
        result = s.take(2)
        assert result == [obj, obj]
        assert result[0] is obj  # Should be same object reference

class TestRangeStream:
    """Test range stream functionality."""
    
    def test_should_generate_default_range(self):
        s = range_stream()
        result = s.take(5)
        assert result == [0, 1, 2, 3, 4]
    
    def test_should_generate_custom_start_range(self):
        s = range_stream(10)
        result = s.take(4)
        assert result == [10, 11, 12, 13]
    
    def test_should_generate_custom_step_range(self):
        s = range_stream(0, 5)
        result = s.take(4)
        assert result == [0, 5, 10, 15]
    
    def test_should_generate_negative_step_range(self):
        s = range_stream(10, -2)
        result = s.take(4)
        assert result == [10, 8, 6, 4]

class TestFromIterable:
    """Test stream creation from iterables."""
    
    def test_should_create_stream_from_list(self):
        s = from_iterable([1, 2, 3, 4, 5])
        result = s.take(3)
        assert result == [1, 2, 3]
    
    def test_should_create_stream_from_generator(self):
        def number_gen():
            yield from range(5, 10)
        
        s = from_iterable(number_gen())
        result = s.take(3)
        assert result == [5, 6, 7]
    
    def test_should_handle_empty_iterable(self):
        s = from_iterable([])
        result = s.take(5)
        assert result == []
    
    def test_should_not_extend_beyond_iterable(self):
        s = from_iterable([1, 2, 3])
        result = s.take(10)  # Request more than available
        assert result == [1, 2, 3]

class TestStreamAdvancedOperations:
    """Test advanced stream operations."""
    
    def test_should_take_while_predicate_true(self):
        s = stream(1, lambda x: x + 1)
        small_numbers = s.take_while(lambda x: x < 5)
        result = small_numbers.take(10)  # Request more than available
        assert result == [1, 2, 3, 4]
    
    def test_should_skip_elements(self):
        s = stream(1, lambda x: x + 1)
        skipped = s.skip(3)
        result = skipped.take(3)
        assert result == [4, 5, 6]
    
    def test_should_enumerate_elements(self):
        s = stream('a', lambda c: chr(ord(c) + 1))
        enumerated = s.enumerate()
        result = enumerated.take(3)
        assert result == [(0, 'a'), (1, 'b'), (2, 'c')]
    
    def test_should_enumerate_with_custom_start(self):
        s = repeat("x")
        enumerated = s.enumerate(start=10)
        result = enumerated.take(3)
        assert result == [(10, 'x'), (11, 'x'), (12, 'x')]
    
    def test_should_zip_two_streams(self):
        s1 = stream(1, lambda x: x + 1)
        s2 = stream('a', lambda c: chr(ord(c) + 1))
        zipped = s1.zip(s2)
        result = zipped.take(3)
        assert result == [(1, 'a'), (2, 'b'), (3, 'c')]
    
    def test_should_scan_accumulate_values(self):
        s = stream(1, lambda x: x + 1)
        running_sum = s.scan(lambda acc, x: acc + x, 0)
        result = running_sum.take(6)
        assert result == [0, 1, 3, 6, 10, 15]  # 0, 0+1, 1+2, 3+3, 6+4, 10+5

class TestSpecialStreams:
    """Test special purpose streams."""
    
    def test_fibonacci_stream(self):
        fib = fibonacci()
        result = fib.take(10)
        assert result == [0, 1, 1, 2, 3, 5, 8, 13, 21, 34]
    
    def test_primes_stream(self):
        prime_stream = primes()
        result = prime_stream.take(5)
        assert result == [2, 3, 5, 7, 11]
    
    def test_should_verify_larger_primes(self):
        prime_stream = primes()
        result = prime_stream.take(10)
        expected_primes = [2, 3, 5, 7, 11, 13, 17, 19, 23, 29]
        assert result == expected_primes

class TestStreamConcatenation:
    """Test stream concatenation operations."""
    
    def test_should_concat_finite_streams(self):
        s1 = from_iterable([1, 2, 3])
        s2 = from_iterable([4, 5, 6])
        combined = concat(s1, s2)
        result = combined.take(10)
        assert result == [1, 2, 3, 4, 5, 6]
    
    def test_should_concat_mixed_streams(self):
        finite = from_iterable([1, 2])
        infinite = stream(10, lambda x: x + 1)
        combined = concat(finite, infinite)
        result = combined.take(5)
        assert result == [1, 2, 10, 11, 12]
    
    def test_should_concat_multiple_streams(self):
        s1 = from_iterable([1])
        s2 = from_iterable([2])
        s3 = from_iterable([3])
        combined = concat(s1, s2, s3)
        result = combined.take(5)
        assert result == [1, 2, 3]

class TestIterateStream:
    """Test iterate stream functionality."""
    
    def test_should_iterate_with_function(self):
        powers_of_2 = iterate(lambda x: x * 2, 1)
        result = powers_of_2.take(5)
        assert result == [1, 2, 4, 8, 16]
    
    def test_should_iterate_with_addition(self):
        incremental = iterate(lambda x: x + 3, 0)
        result = incremental.take(4)
        assert result == [0, 3, 6, 9]
    
    def test_should_be_equivalent_to_stream(self):
        # iterate should be equivalent to stream
        iterated = iterate(lambda x: x + 1, 5)
        streamed = stream(5, lambda x: x + 1)
        
        assert iterated.take(5) == streamed.take(5)

class TestStreamCycling:
    """Test stream cycling operations."""
    
    def test_should_cycle_finite_stream(self):
        finite = from_iterable([1, 2, 3])
        cycled = finite.cycle()
        result = cycled.take(8)
        assert result == [1, 2, 3, 1, 2, 3, 1, 2]
    
    def test_should_handle_single_element_cycle(self):
        single = from_iterable([42])
        cycled = single.cycle()
        result = cycled.take(5)
        assert result == [42, 42, 42, 42, 42]
    
    def test_should_handle_empty_cycle(self):
        empty = from_iterable([])
        cycled = empty.cycle()
        result = cycled.take(3)
        assert result == []

class TestStreamComplexScenarios:
    """Test complex real-world stream scenarios."""
    
    def test_mathematical_sequence_processing(self):
        """Test processing mathematical sequences."""
        # Generate squares of even numbers
        naturals = stream(1, lambda x: x + 1)
        evens = naturals.filter(lambda x: x % 2 == 0)
        squares = evens.map(lambda x: x * x)
        
        result = squares.take(5)
        assert result == [4, 16, 36, 64, 100]  # 2², 4², 6², 8², 10²
    
    def test_string_processing_stream(self):
        """Test string processing with streams."""
        # Generate alphabet and process
        alphabet = stream('a', lambda c: chr(ord(c) + 1))
        vowels = alphabet.filter(lambda c: c in 'aeiou')
        uppercased = vowels.map(str.upper)
        
        result = uppercased.take(5)
        assert result == ['A', 'E', 'I', 'O', 'U']
    
    def test_data_pipeline_simulation(self):
        """Test simulating a data processing pipeline."""
        # Simulate sensor data stream
        sensor_data = stream(20.0, lambda temp: temp + 0.1)  # Temperature readings
        
        # Filter out readings above threshold
        normal_readings = sensor_data.filter(lambda temp: temp < 25.0)
        
        # Convert to Fahrenheit
        fahrenheit = normal_readings.map(lambda c: c * 9/5 + 32)
        
        # Take readings for analysis
        result = fahrenheit.take(10)
        
        # Verify first few conversions
        assert abs(result[0] - 68.0) < 0.01  # 20C -> 68F
        assert abs(result[1] - 68.18) < 0.01  # 20.1C -> 68.18F
        assert len(result) == 10
    
    def test_collatz_sequence(self):
        """Test generating Collatz sequence."""
        def collatz_next(n):
            if n % 2 == 0:
                return n // 2
            else:
                return 3 * n + 1
        
        # Start with 13
        collatz = stream(13, collatz_next)
        
        # Take until we get close to 1 (but don't go infinite)
        sequence = collatz.take_while(lambda x: x > 1).take(20)
        
        # Verify start of Collatz sequence for 13
        assert sequence[0] == 13
        assert sequence[1] == 40  # 3*13 + 1
        assert sequence[2] == 20  # 40/2
        assert sequence[3] == 10  # 20/2
        assert sequence[4] == 5   # 10/2
    
    def test_stream_aggregation_and_windowing(self):
        """Test windowing and aggregation operations."""
        # Generate incremental values
        values = stream(1, lambda x: x + 1)
        
        # Create running sums (windowed aggregation)
        running_sums = values.scan(lambda acc, x: acc + x, 0)
        
        # Skip initial zero and take results
        sums = running_sums.skip(1).take(5)
        assert sums == [1, 3, 6, 10, 15]  # Triangle numbers
        
        # Create moving average simulation (simplified)
        numbers = from_iterable([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
        windowed = numbers.enumerate().map(lambda indexed: indexed[1])
        result = windowed.take(5)
        assert result == [1, 2, 3, 4, 5]

class TestStreamPerformance:
    """Test stream performance characteristics."""
    
    def test_should_handle_large_takes_efficiently(self):
        """Test that large takes don't cause memory issues."""
        s = stream(1, lambda x: x + 1)
        
        # This should complete without memory issues
        large_result = s.take(10000)
        
        assert len(large_result) == 10000
        assert large_result[0] == 1
        assert large_result[-1] == 10000
    
    def test_should_not_precompute_unused_values(self):
        """Verify lazy evaluation for performance."""
        computation_count = 0
        
        def expensive_computation(x):
            nonlocal computation_count
            computation_count += 1
            # Simulate expensive operation
            return x * x
        
        s = stream(1, lambda x: x + 1)
        expensive = s.map(expensive_computation)
        
        # Creating the mapped stream shouldn't trigger computations
        assert computation_count == 0
        
        # Taking only 3 should only compute 3 values
        result = expensive.take(3)
        assert computation_count == 3
        assert result == [1, 4, 9]

class TestStreamErrorHandling:
    """Test error handling in streams."""
    
    def test_should_handle_function_exceptions_gracefully(self):
        """Test that exceptions in stream functions are handled."""
        def potentially_failing(x):
            if x == 5:
                raise ValueError("Cannot process 5")
            return x + 1
        
        s = stream(1, potentially_failing)
        
        # Should work until we hit the problematic value
        with pytest.raises(ValueError, match="Cannot process 5"):
            s.take(10)
    
    def test_should_handle_empty_iterables_in_operations(self):
        """Test operations on empty streams."""
        empty = from_iterable([])
        
        # All operations should handle empty streams gracefully
        assert empty.take(5) == []
        assert empty.map(lambda x: x * 2).take(5) == []
        assert empty.filter(lambda x: True).take(5) == []
        assert empty.skip(5).take(5) == []
    
    def test_should_handle_none_values(self):
        """Test streams containing None values."""
        none_stream = from_iterable([1, None, 3, None, 5])
        
        # Should preserve None values
        result = none_stream.take(5)
        assert result == [1, None, 3, None, 5]
        
        # Should filter None values correctly
        non_nones = none_stream.filter(lambda x: x is not None)
        result = non_nones.take(5)
        assert result == [1, 3, 5]

class TestStreamIteratorProtocol:
    """Test that streams properly implement iterator protocol."""
    
    def test_should_be_iterable(self):
        """Test that streams can be used in for loops."""
        s = from_iterable([1, 2, 3, 4, 5])
        
        result = []
        for value in s:
            result.append(value)
            if len(result) >= 3:  # Prevent infinite loop
                break
        
        assert result == [1, 2, 3]
    
    def test_should_work_with_list_constructor(self):
        """Test conversion to list (careful with infinite streams)."""
        finite = from_iterable([1, 2, 3])
        result = list(finite)
        assert result == [1, 2, 3]
    
    def test_should_work_with_zip_function(self):
        """Test using streams with built-in zip."""
        s1 = from_iterable([1, 2, 3, 4])
        s2 = from_iterable(['a', 'b', 'c', 'd'])
        
        result = list(zip(s1, s2))
        assert result == [(1, 'a'), (2, 'b'), (3, 'c'), (4, 'd')]

class TestProvedRules:
    """Rules proved in Lean (stream section of proofs/lean/Uncode/Level2.lean), about a model.
    These tests hold this code to them; they do not prove the code."""

    @staticmethod
    def nat():
        return stream(0, lambda x: x + 1)

    def test_take_gives_exactly_n_and_more_only_adds(self):
        for n in range(0, 31):
            got = self.nat().take(n)
            assert got == list(range(n))                                  # exactly n, the k-th is the k-th
            assert self.nat().take(n + 7)[:n] == got                      # taking more only adds at the end

    def test_a_stream_is_a_value_even_from_a_one_shot_source(self):
        s = self.nat()
        assert s.take(3) == s.take(3)
        one = from_iterable(iter([1, 2, 3]))
        assert one.take(2) == [1, 2] and one.take(3) == [1, 2, 3]
        assert one.map(lambda x: x * 2).take(5) == [2, 4, 6]
        gen = from_iterable(x for x in range(4))
        assert gen.take(4) == gen.take(4) == [0, 1, 2, 3]

    def test_lazy_take_calls_next_n_minus_1_times(self):
        for n in range(1, 11):
            calls = []

            def nxt(x):
                calls.append(x)
                assert x < n - 1, "looked too far"
                return x + 1

            stream(0, nxt).take(n)
            assert len(calls) == n - 1

    def test_map_then_take_is_take_then_map(self):
        f, g = (lambda x: x * 3), (lambda x: x + 1)
        assert self.nat().map(f).take(9) == [f(x) for x in self.nat().take(9)]
        assert self.nat().map(lambda x: x).take(9) == self.nat().take(9)
        assert self.nat().map(f).map(g).take(9) == self.nat().map(lambda x: g(f(x))).take(9)

    def test_skip_then_take(self):
        for k in range(7):
            for n in range(7):
                assert self.nat().skip(k).take(n) == self.nat().take(k + n)[k:]
                assert self.nat().skip(k).skip(n).take(4) == self.nat().skip(k + n).take(4)

    def test_repeat(self):
        assert repeat(7).take(4) == [7, 7, 7, 7]
        assert repeat(7).take(5) == stream(7, lambda x: x).take(5)
        assert repeat(2).map(lambda x: x + 1).take(3) == repeat(3).take(3)

    def test_filter_lets_only_matches_through_in_order(self):
        even = lambda x: x % 2 == 0
        got = self.nat().filter(even).take(6)
        assert got == [0, 2, 4, 6, 8, 10]
        assert self.nat().filter(lambda x: True).take(5) == self.nat().take(5)
        assert self.nat().filter(even).take(3) == got[:3]

    def test_zip_pairs_position_by_position(self):
        assert self.nat().zip(self.nat().map(lambda x: x * x)).take(4) == [(0, 0), (1, 1), (2, 4), (3, 9)]

    def test_cycle_of_a_stream_with_no_end_does_not_hang(self):
        assert self.nat().cycle().take(4) == [0, 1, 2, 3]
        assert from_iterable([1, 2]).cycle().take(5) == [1, 2, 1, 2, 1]
        assert from_iterable([]).cycle().take(3) == []
