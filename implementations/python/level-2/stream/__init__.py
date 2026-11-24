"""
stream — Lazy Infinite Sequences

Provides lazy, infinite sequences that are computed on demand,
enabling efficient processing of potentially infinite data streams.
"""

from typing import (
    Callable, TypeVar, Generic, Union, Optional, List, Iterator, 
    Iterable, Any, Tuple
)
from itertools import islice, count, repeat as itertools_repeat
from abc import ABC, abstractmethod

T = TypeVar('T')
U = TypeVar('U')

class Stream(Generic[T]):
    """
    Represents a lazy, potentially infinite stream of values.
    
    Streams are evaluated lazily - values are only computed when requested.
    This allows for efficient handling of infinite sequences.
    """
    
    def __init__(self, generator_fn: Callable[[], Iterator[T]]):
        """
        Initialize a stream with a generator function.
        
        Args:
            generator_fn: Function that returns an iterator when called
        """
        self._generator_fn = generator_fn
        
    def __iter__(self) -> Iterator[T]:
        """Make Stream iterable."""
        return self._generator_fn()
    
    def take(self, n: int) -> List[T]:
        """
        Take the first n elements from the stream.
        
        Args:
            n: Number of elements to take
            
        Returns:
            List containing first n elements
            
        Example:
            >>> s = stream(1, lambda x: x + 1)
            >>> s.take(5)
            [1, 2, 3, 4, 5]
        """
        return list(islice(self, n))
    
    def map(self, fn: Callable[[T], U]) -> 'Stream[U]':
        """
        Apply function lazily to each element in the stream.
        
        Args:
            fn: Function to apply to each element
            
        Returns:
            New stream with transformed elements
            
        Example:
            >>> s = stream(1, lambda x: x + 1)
            >>> doubled = s.map(lambda x: x * 2)
            >>> doubled.take(3)
            [2, 4, 6]
        """
        def mapped_generator():
            for item in self:
                yield fn(item)
        
        return Stream(mapped_generator)
    
    def filter(self, predicate: Callable[[T], bool]) -> 'Stream[T]':
        """
        Filter stream elements lazily based on predicate.
        
        Args:
            predicate: Function that returns True for elements to keep
            
        Returns:
            New stream containing only matching elements
            
        Example:
            >>> s = stream(1, lambda x: x + 1)
            >>> evens = s.filter(lambda x: x % 2 == 0)
            >>> evens.take(3)
            [2, 4, 6]
        """
        def filtered_generator():
            for item in self:
                if predicate(item):
                    yield item
        
        return Stream(filtered_generator)
    
    def take_while(self, predicate: Callable[[T], bool]) -> 'Stream[T]':
        """
        Take elements while predicate returns True.
        
        Args:
            predicate: Function that returns True to continue taking
            
        Returns:
            New stream that stops when predicate fails
            
        Example:
            >>> s = stream(1, lambda x: x + 1)
            >>> small_numbers = s.take_while(lambda x: x < 5)
            >>> small_numbers.take(10)  # Will only get [1, 2, 3, 4]
            [1, 2, 3, 4]
        """
        def take_while_generator():
            for item in self:
                if predicate(item):
                    yield item
                else:
                    break
        
        return Stream(take_while_generator)
    
    def skip(self, n: int) -> 'Stream[T]':
        """
        Skip the first n elements.
        
        Args:
            n: Number of elements to skip
            
        Returns:
            New stream starting after the skipped elements
            
        Example:
            >>> s = stream(1, lambda x: x + 1)
            >>> skipped = s.skip(3)
            >>> skipped.take(3)
            [4, 5, 6]
        """
        def skip_generator():
            iterator = iter(self)
            # Skip first n elements
            for _ in range(n):
                try:
                    next(iterator)
                except StopIteration:
                    break
            # Yield remaining elements
            yield from iterator
        
        return Stream(skip_generator)
    
    def enumerate(self, start: int = 0) -> 'Stream[Tuple[int, T]]':
        """
        Enumerate stream elements with indices.
        
        Args:
            start: Starting index value
            
        Returns:
            Stream of (index, value) tuples
            
        Example:
            >>> s = stream('a', lambda c: chr(ord(c) + 1))
            >>> indexed = s.enumerate()
            >>> indexed.take(3)
            [(0, 'a'), (1, 'b'), (2, 'c')]
        """
        def enumerate_generator():
            for i, item in enumerate(self, start):
                yield (i, item)
        
        return Stream(enumerate_generator)
    
    def zip(self, other: 'Stream[U]') -> 'Stream[Tuple[T, U]]':
        """
        Zip this stream with another stream.
        
        Args:
            other: Stream to zip with
            
        Returns:
            Stream of tuples from both streams
            
        Example:
            >>> s1 = stream(1, lambda x: x + 1)
            >>> s2 = stream('a', lambda c: chr(ord(c) + 1))
            >>> zipped = s1.zip(s2)
            >>> zipped.take(3)
            [(1, 'a'), (2, 'b'), (3, 'c')]
        """
        def zip_generator():
            for item1, item2 in zip(self, other):
                yield (item1, item2)
        
        return Stream(zip_generator)
    
    def cycle(self) -> 'Stream[T]':
        """
        Repeat the stream elements infinitely in cycles.
        
        Returns:
            Stream that cycles through original elements infinitely
            
        Example:
            >>> finite_stream = Stream(lambda: iter([1, 2, 3]))
            >>> cycled = finite_stream.cycle()
            >>> cycled.take(7)
            [1, 2, 3, 1, 2, 3, 1]
        """
        def cycle_generator():
            # Hand each element on as it comes, and keep it for the later rounds. Reading the
            # whole stream first would never end on an infinite one.
            elements = []
            for item in self:
                elements.append(item)
                yield item
            while elements:
                yield from elements
        
        return Stream(cycle_generator)
    
    def scan(self, fn: Callable[[U, T], U], initial: U) -> 'Stream[U]':
        """
        Accumulate results using a function (like reduce, but yields intermediates).
        
        Args:
            fn: Function to apply for accumulation
            initial: Initial accumulator value
            
        Returns:
            Stream of accumulated results
            
        Example:
            >>> s = stream(1, lambda x: x + 1)
            >>> running_sum = s.scan(lambda acc, x: acc + x, 0)
            >>> running_sum.take(5)
            [0, 1, 3, 6, 10]  # [0, 0+1, 1+2, 3+3, 6+4]
        """
        def scan_generator():
            accumulator = initial
            yield accumulator
            for item in self:
                accumulator = fn(accumulator, item)
                yield accumulator
        
        return Stream(scan_generator)

def stream(initial: T, next_fn: Callable[[T], T]) -> Stream[T]:
    """
    Create an infinite lazy stream starting with initial value.
    
    Args:
        initial: Starting value for the stream
        next_fn: Function to generate next value from current value
        
    Returns:
        Stream that generates values lazily
        
    Example:
        >>> s = stream(1, lambda x: x + 1)
        >>> s.take(5)
        [1, 2, 3, 4, 5]
    """
    def stream_generator():
        current = initial
        while True:
            yield current
            current = next_fn(current)
    
    return Stream(stream_generator)

def take(stream_obj: Stream[T], n: int) -> List[T]:
    """
    Take the first n elements from a stream.
    
    Args:
        stream_obj: Stream to take from
        n: Number of elements to take
        
    Returns:
        List of first n elements
        
    Example:
        >>> s = stream(1, lambda x: x + 1)
        >>> take(s, 3)
        [1, 2, 3]
    """
    return stream_obj.take(n)

def repeat(value: T) -> Stream[T]:
    """
    Create infinite stream repeating a single value.
    
    Args:
        value: Value to repeat infinitely
        
    Returns:
        Stream that yields the same value forever
        
    Example:
        >>> s = repeat(42)
        >>> s.take(3)
        [42, 42, 42]
    """
    def repeat_generator():
        while True:
            yield value
    
    return Stream(repeat_generator)

def range_stream(start: int = 0, step: int = 1) -> Stream[int]:
    """
    Create infinite stream of integers.
    
    Args:
        start: Starting value
        step: Step between values
        
    Returns:
        Stream of integers
        
    Example:
        >>> s = range_stream(10, 2)
        >>> s.take(5)
        [10, 12, 14, 16, 18]
    """
    def range_generator():
        current = start
        while True:
            yield current
            current += step
    
    return Stream(range_generator)

def from_iterable(iterable: Iterable[T]) -> Stream[T]:
    """
    Create stream from an iterable.
    
    Args:
        iterable: Source iterable
        
    Returns:
        Stream that yields elements from iterable
        
    Example:
        >>> s = from_iterable([1, 2, 3, 4, 5])
        >>> s.take(3)
        [1, 2, 3]
    """
    if iter(iterable) is iterable:
        # Readable once only (an iterator or a generator). A stream is a value, so keep what
        # has been read and replay it to a later reader before asking the source for more.
        source, seen, ended = iterable, [], [False]

        def replay_generator():
            i = 0
            while True:
                if i < len(seen):
                    yield seen[i]
                    i += 1
                    continue
                if ended[0]:
                    return
                try:
                    seen.append(next(source))
                except StopIteration:
                    ended[0] = True
                    return

        return Stream(replay_generator)

    def iterable_generator():
        yield from iterable

    return Stream(iterable_generator)

def fibonacci() -> Stream[int]:
    """
    Create infinite Fibonacci sequence stream.
    
    Returns:
        Stream of Fibonacci numbers
        
    Example:
        >>> fib = fibonacci()
        >>> fib.take(8)
        [0, 1, 1, 2, 3, 5, 8, 13]
    """
    def fib_generator():
        a, b = 0, 1
        while True:
            yield a
            a, b = b, a + b
    
    return Stream(fib_generator)

def primes() -> Stream[int]:
    """
    Create infinite stream of prime numbers using sieve.
    
    Returns:
        Stream of prime numbers
        
    Example:
        >>> prime_stream = primes()
        >>> prime_stream.take(5)
        [2, 3, 5, 7, 11]
    """
    def primes_generator():
        def is_prime(n):
            if n < 2:
                return False
            for i in range(2, int(n ** 0.5) + 1):
                if n % i == 0:
                    return False
            return True
        
        n = 2
        while True:
            if is_prime(n):
                yield n
            n += 1
    
    return Stream(primes_generator)

def concat(*streams: Stream[T]) -> Stream[T]:
    """
    Concatenate multiple streams.
    
    Args:
        streams: Streams to concatenate
        
    Returns:
        Stream that yields from each stream in order
        
    Example:
        >>> s1 = from_iterable([1, 2, 3])
        >>> s2 = from_iterable([4, 5, 6])
        >>> combined = concat(s1, s2)
        >>> combined.take(10)
        [1, 2, 3, 4, 5, 6]
    """
    def concat_generator():
        for stream_obj in streams:
            yield from stream_obj
    
    return Stream(concat_generator)

def iterate(fn: Callable[[T], T], initial: T) -> Stream[T]:
    """
    Create stream by iteratively applying function.
    
    Args:
        fn: Function to apply repeatedly
        initial: Starting value
        
    Returns:
        Stream of iterated values
        
    Example:
        >>> powers_of_2 = iterate(lambda x: x * 2, 1)
        >>> powers_of_2.take(5)
        [1, 2, 4, 8, 16]
    """
    return stream(initial, fn)

# Convenience functions for functional composition
def map_stream(fn: Callable[[T], U], stream_obj: Stream[T]) -> Stream[U]:
    """Functional version of stream.map()."""
    return stream_obj.map(fn)

def filter_stream(predicate: Callable[[T], bool], stream_obj: Stream[T]) -> Stream[T]:
    """Functional version of stream.filter()."""
    return stream_obj.filter(predicate)

__all__ = [
    'Stream',
    'stream', 'take', 'repeat', 'range_stream', 'from_iterable',
    'fibonacci', 'primes', 'concat', 'iterate',
    'map_stream', 'filter_stream'
]