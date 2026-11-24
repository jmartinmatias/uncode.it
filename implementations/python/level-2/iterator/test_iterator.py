"""
Comprehensive test suite for the iterator primitive.

Tests all spec-defined behaviors, laws, and edge cases.
30+ scenarios covering all iterator types, composition, and reset behavior.
"""

import builtins
import pytest

builtins_map = builtins.map
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    IteratorExhausted,
    IteratorProtocol,
    SequenceIterator,
    MappedIterator,
    FilteredIterator,
    TakenIterator,
    DroppedIterator,
    iterator,
    has_next,
    next_item,
    reset,
    map,
    filter,
    take,
    drop,
    fold,
    to_list,
)


# ---------------------------------------------------------------------------
# Basic iterator creation
# ---------------------------------------------------------------------------

class TestIteratorCreation:
    def test_iterator_from_list(self):
        it = iterator([1, 2, 3])
        assert isinstance(it, SequenceIterator)

    def test_iterator_from_empty_list(self):
        it = iterator([])
        assert not has_next(it)

    def test_iterator_from_single_element(self):
        it = iterator([42])
        assert has_next(it)
        assert next_item(it) == 42
        assert not has_next(it)

    def test_iterator_from_string(self):
        it = iterator("abc")
        assert to_list(it) == ["a", "b", "c"]

    def test_iterator_from_tuple(self):
        it = iterator((1, 2, 3))
        assert to_list(it) == [1, 2, 3]

    def test_iterator_from_range(self):
        it = iterator(range(5))
        assert to_list(it) == [0, 1, 2, 3, 4]

    def test_iterator_from_mixed_types(self):
        it = iterator([1, "two", 3.0, None])
        assert to_list(it) == [1, "two", 3.0, None]


# ---------------------------------------------------------------------------
# has_next / next_item
# ---------------------------------------------------------------------------

class TestHasNextAndNext:
    def test_has_next_true_initially(self):
        it = iterator([1, 2, 3])
        assert has_next(it) is True

    def test_has_next_false_after_exhaustion(self):
        it = iterator([1])
        next_item(it)
        assert has_next(it) is False

    def test_next_returns_elements_in_order(self):
        it = iterator([10, 20, 30])
        assert next_item(it) == 10
        assert next_item(it) == 20
        assert next_item(it) == 30

    def test_next_raises_when_exhausted(self):
        it = iterator([])
        with pytest.raises(IteratorExhausted):
            next_item(it)

    def test_next_raises_after_exhaustion(self):
        it = iterator([1])
        next_item(it)
        with pytest.raises(IteratorExhausted):
            next_item(it)

    def test_has_next_does_not_consume(self):
        """Calling has_next multiple times should not advance the iterator"""
        it = iterator([1, 2])
        assert has_next(it) is True
        assert has_next(it) is True
        assert next_item(it) == 1


# ---------------------------------------------------------------------------
# reset
# ---------------------------------------------------------------------------

class TestReset:
    def test_reset_after_partial_iteration(self):
        it = iterator([1, 2, 3])
        next_item(it)
        next_item(it)
        reset(it)
        assert next_item(it) == 1

    def test_reset_after_exhaustion(self):
        it = iterator([1, 2, 3])
        to_list(it)  # exhaust
        assert not has_next(it)
        reset(it)
        assert has_next(it)
        assert to_list(it) == [1, 2, 3]

    def test_reset_idempotent(self):
        """reset; reset same as single reset"""
        it = iterator([1, 2, 3])
        next_item(it)
        reset(it)
        reset(it)
        assert to_list(it) == [1, 2, 3]

    def test_reset_on_empty_iterator(self):
        it = iterator([])
        reset(it)
        assert not has_next(it)

    def test_reset_in_middle(self):
        it = iterator([1, 2, 3, 4, 5])
        assert next_item(it) == 1
        assert next_item(it) == 2
        reset(it)
        assert next_item(it) == 1
        assert next_item(it) == 2
        assert next_item(it) == 3


# ---------------------------------------------------------------------------
# map
# ---------------------------------------------------------------------------

class TestMap:
    def test_map_doubles_elements(self):
        it = map(iterator([1, 2, 3]), lambda x: x * 2)
        assert to_list(it) == [2, 4, 6]

    def test_map_empty_iterator(self):
        it = map(iterator([]), lambda x: x * 2)
        assert to_list(it) == []

    def test_map_string_transform(self):
        it = map(iterator(["a", "b", "c"]), str.upper)
        assert to_list(it) == ["A", "B", "C"]

    def test_map_is_lazy(self):
        """Map should not evaluate until next() is called"""
        calls = []
        def track(x):
            calls.append(x)
            return x * 2
        it = map(iterator([1, 2, 3]), track)
        assert calls == []  # not evaluated yet
        next_item(it)
        assert calls == [1]  # only one element evaluated

    def test_map_reset(self):
        it = map(iterator([1, 2, 3]), lambda x: x * 2)
        assert next_item(it) == 2
        reset(it)
        assert to_list(it) == [2, 4, 6]

    def test_map_chain(self):
        it = map(map(iterator([1, 2, 3]), lambda x: x + 1), lambda x: x * 2)
        assert to_list(it) == [4, 6, 8]  # (1+1)*2, (2+1)*2, (3+1)*2

    def test_map_method_syntax(self):
        """Test chaining via method syntax"""
        it = iterator([1, 2, 3]).map(lambda x: x * 10)
        assert to_list(it) == [10, 20, 30]


# ---------------------------------------------------------------------------
# filter
# ---------------------------------------------------------------------------

class TestFilter:
    def test_filter_keeps_matching(self):
        it = filter(iterator([1, 2, 3, 4]), lambda x: x > 2)
        assert to_list(it) == [3, 4]

    def test_filter_empty(self):
        it = filter(iterator([]), lambda x: x > 0)
        assert to_list(it) == []

    def test_filter_none_pass(self):
        it = filter(iterator([1, 2, 3]), lambda x: x > 10)
        assert to_list(it) == []

    def test_filter_all_pass(self):
        it = filter(iterator([1, 2, 3]), lambda x: True)
        assert to_list(it) == [1, 2, 3]

    def test_filter_even_numbers(self):
        it = filter(iterator(range(1, 7)), lambda x: x % 2 == 0)
        assert to_list(it) == [2, 4, 6]

    def test_filter_has_next_advances_to_match(self):
        """has_next should correctly peek ahead to find next match"""
        it = filter(iterator([1, 3, 5, 2, 4]), lambda x: x % 2 == 0)
        assert has_next(it) is True
        assert next_item(it) == 2

    def test_filter_reset(self):
        it = filter(iterator([1, 2, 3, 4, 5]), lambda x: x % 2 == 1)
        next_item(it)  # consumes 1
        reset(it)
        assert to_list(it) == [1, 3, 5]

    def test_filter_method_syntax(self):
        it = iterator([1, 2, 3, 4, 5]).filter(lambda x: x > 3)
        assert to_list(it) == [4, 5]


# ---------------------------------------------------------------------------
# take
# ---------------------------------------------------------------------------

class TestTake:
    def test_take_first_n(self):
        it = take(iterator([1, 2, 3, 4, 5]), 3)
        assert to_list(it) == [1, 2, 3]

    def test_take_zero(self):
        it = take(iterator([1, 2, 3]), 0)
        assert to_list(it) == []

    def test_take_more_than_available(self):
        it = take(iterator([1, 2]), 5)
        assert to_list(it) == [1, 2]

    def test_take_empty_iterator(self):
        it = take(iterator([]), 3)
        assert to_list(it) == []

    def test_take_exactly_available(self):
        it = take(iterator([1, 2, 3]), 3)
        assert to_list(it) == [1, 2, 3]

    def test_take_reset(self):
        it = take(iterator([1, 2, 3, 4]), 2)
        to_list(it)
        reset(it)
        assert to_list(it) == [1, 2]

    def test_take_method_syntax(self):
        it = iterator([1, 2, 3, 4, 5]).take(2)
        assert to_list(it) == [1, 2]


# ---------------------------------------------------------------------------
# drop
# ---------------------------------------------------------------------------

class TestDrop:
    def test_drop_first_n(self):
        it = drop(iterator([1, 2, 3, 4]), 2)
        assert to_list(it) == [3, 4]

    def test_drop_zero(self):
        it = drop(iterator([1, 2, 3]), 0)
        assert to_list(it) == [1, 2, 3]

    def test_drop_all(self):
        it = drop(iterator([1, 2, 3]), 3)
        assert to_list(it) == []

    def test_drop_more_than_available(self):
        it = drop(iterator([1, 2]), 5)
        assert to_list(it) == []

    def test_drop_empty_iterator(self):
        it = drop(iterator([]), 3)
        assert to_list(it) == []

    def test_drop_reset(self):
        it = drop(iterator([1, 2, 3, 4, 5]), 2)
        next_item(it)  # consume one
        reset(it)
        assert to_list(it) == [3, 4, 5]

    def test_drop_method_syntax(self):
        it = iterator([1, 2, 3, 4, 5]).drop(3)
        assert to_list(it) == [4, 5]


# ---------------------------------------------------------------------------
# fold
# ---------------------------------------------------------------------------

class TestFold:
    def test_fold_sum(self):
        result = fold(iterator([1, 2, 3, 4, 5]), 0, lambda acc, x: acc + x)
        assert result == 15

    def test_fold_product(self):
        result = fold(iterator([1, 2, 3, 4]), 1, lambda acc, x: acc * x)
        assert result == 24

    def test_fold_empty_returns_initial(self):
        result = fold(iterator([]), 99, lambda acc, x: acc + x)
        assert result == 99

    def test_fold_consumes_iterator(self):
        it = iterator([1, 2, 3])
        fold(it, 0, lambda acc, x: acc + x)
        assert not has_next(it)

    def test_fold_string_concat(self):
        result = fold(iterator(["a", "b", "c"]), "", lambda acc, x: acc + x)
        assert result == "abc"

    def test_fold_method_syntax(self):
        result = iterator([1, 2, 3]).fold(0, lambda acc, x: acc + x)
        assert result == 6


# ---------------------------------------------------------------------------
# to_list
# ---------------------------------------------------------------------------

class TestToList:
    def test_to_list_basic(self):
        assert to_list(iterator([1, 2, 3])) == [1, 2, 3]

    def test_to_list_empty(self):
        assert to_list(iterator([])) == []

    def test_to_list_consumes_iterator(self):
        it = iterator([1, 2, 3])
        to_list(it)
        assert not has_next(it)

    def test_to_list_single_element(self):
        assert to_list(iterator([42])) == [42]

    def test_to_list_method_syntax(self):
        assert iterator([1, 2, 3]).to_list() == [1, 2, 3]


# ---------------------------------------------------------------------------
# Composition
# ---------------------------------------------------------------------------

class TestComposition:
    def test_map_then_filter(self):
        """map first, then filter on mapped values"""
        it = filter(map(iterator([1, 2, 3, 4, 5]), lambda x: x * 2), lambda x: x > 6)
        assert to_list(it) == [8, 10]

    def test_filter_then_map(self):
        """filter first, then map on remaining"""
        it = map(filter(iterator([1, 2, 3, 4, 5]), lambda x: x % 2 == 0), lambda x: x * 10)
        assert to_list(it) == [20, 40]

    def test_take_then_drop(self):
        """take n then drop m from a source"""
        # take 4 from [1..10], then drop first 2 of those → [3, 4]
        it = drop(take(iterator(range(1, 11)), 4), 2)
        assert to_list(it) == [3, 4]

    def test_drop_then_take(self):
        """drop first n, then take next m"""
        it = take(drop(iterator(range(1, 11)), 3), 4)
        assert to_list(it) == [4, 5, 6, 7]

    def test_map_filter_take_chain(self):
        """Full pipeline: map → filter → take"""
        it = take(
            filter(
                map(iterator(range(1, 20)), lambda x: x * x),
                lambda x: x % 2 == 1  # odd squares
            ),
            4
        )
        assert to_list(it) == [1, 9, 25, 49]

    def test_method_chaining(self):
        """Fluent method chaining"""
        result = (
            iterator(range(1, 11))
            .filter(lambda x: x % 2 == 0)
            .map(lambda x: x * x)
            .take(3)
            .to_list()
        )
        assert result == [4, 16, 36]  # squares of 2, 4, 6

    def test_fold_after_filter_map(self):
        """fold consumes a composed iterator"""
        result = (
            iterator(range(1, 6))
            .filter(lambda x: x % 2 == 1)
            .map(lambda x: x * 2)
            .fold(0, lambda acc, x: acc + x)
        )
        # Odd numbers 1,3,5 → doubled 2,6,10 → sum = 18
        assert result == 18

    def test_reset_composed_iterator(self):
        """Reset propagates through composed iterators"""
        it = map(filter(iterator([1, 2, 3, 4, 5]), lambda x: x % 2 == 1), lambda x: x * 10)
        first_run = to_list(it)
        reset(it)
        second_run = to_list(it)
        assert first_run == second_run == [10, 30, 50]


# ---------------------------------------------------------------------------
# Python iterator protocol
# ---------------------------------------------------------------------------

class TestPythonProtocol:
    def test_for_loop_integration(self):
        """Iterators should work in Python for loops"""
        result = []
        for item in iterator([1, 2, 3]):
            result.append(item)
        assert result == [1, 2, 3]

    def test_list_comprehension(self):
        result = [x for x in iterator([10, 20, 30])]
        assert result == [10, 20, 30]

    def test_mapped_iterator_in_for_loop(self):
        result = [x for x in map(iterator([1, 2, 3]), lambda x: x * 2)]
        assert result == [2, 4, 6]

    def test_exhaustion_stops_for_loop(self):
        it = iterator([1, 2, 3])
        next_item(it)
        result = list(it)
        assert result == [2, 3]


# ---------------------------------------------------------------------------
# Nested iterators
# ---------------------------------------------------------------------------

class TestNestedIterators:
    def test_iterator_of_iterators(self):
        """Iterate over iterators"""
        inner_lists = [[1, 2], [3, 4], [5, 6]]
        outer = iterator(inner_lists)
        results = []
        while has_next(outer):
            inner = iterator(next_item(outer))
            results.extend(to_list(inner))
        assert results == [1, 2, 3, 4, 5, 6]

    def test_large_iterator(self):
        """Test with reasonably large input"""
        it = iterator(range(1000))
        total = fold(it, 0, lambda acc, x: acc + x)
        assert total == sum(range(1000))

    def test_multiple_resets_and_iterations(self):
        it = iterator([1, 2, 3])
        for _ in range(3):
            reset(it)
            assert to_list(it) == [1, 2, 3]


class I:
    """The names imported at the top of this file, under one roof for the rule tests."""
    iterator, map, filter, take, drop = staticmethod(iterator), staticmethod(map), staticmethod(filter), staticmethod(take), staticmethod(drop)
    fold, to_list = staticmethod(fold), staticmethod(to_list)


class TestProvedRules:
    """Rules proved in Lean (iterator section of proofs/lean/Uncode/Level2.lean), about a model.
    These tests hold this code to them; they do not prove the code."""

    def test_has_next_and_next_agree_and_walk_in_order(self):
        for n in range(9):
            it, seen = I.iterator(range(n)), []
            while it.has_next():
                seen.append(it.next())
            assert seen == list(range(n))
            with pytest.raises(IteratorExhausted):
                it.next()

    def test_asking_too_often_inside_a_python_loop_is_an_error_not_a_short_answer(self):
        it = I.iterator([1, 2])
        with pytest.raises(IteratorExhausted):
            list(builtins_map(lambda _: it.next(), range(5)))
        assert list(I.iterator([1, 2])) == [1, 2]          # Python's own for-loop protocol still ends cleanly

    def test_reset_brings_everything_back(self):
        it = I.iterator([1, 2, 3, 4])
        it.next()
        it.next()
        it.reset()
        assert I.to_list(it) == [1, 2, 3, 4]
        it.reset()
        it.reset()
        assert I.to_list(it) == [1, 2, 3, 4]

    def test_take_and_drop(self):
        everything = list(range(6))
        for n in range(8):
            assert I.to_list(I.take(I.iterator(everything), n)) + I.to_list(I.drop(I.iterator(everything), n)) == everything
            for m in range(5):
                assert I.to_list(I.take(I.drop(I.iterator(everything), n), m)) == everything[n:n + m]
        assert I.to_list(I.take(I.iterator([1, 2, 3, 4]), 2.5)) == [1, 2]      # never more than asked
        assert I.to_list(I.drop(I.iterator([1, 2, 3, 4]), 2.5)) == [3, 4]
        assert I.to_list(I.take(I.iterator([1, 2]), float("nan"))) == []
        assert I.to_list(I.take(I.iterator([1, 2]), float("inf"))) == [1, 2]

    def test_the_corrected_law_1(self):
        f, p = (lambda x: x * 2), (lambda x: x > 2)
        left = I.to_list(I.filter(I.map(I.iterator([1, 2, 3]), f), p))
        assert left == I.to_list(I.map(I.filter(I.iterator([1, 2, 3]), lambda x: p(f(x))), f)) == [4, 6]
        assert left != I.to_list(I.map(I.filter(I.iterator([1, 2, 3]), p), f))  # the law as first written

    def test_fold_sees_every_element_once_in_order(self):
        assert I.fold(I.iterator([3, 1, 2]), [], lambda acc, x: acc + [x]) == [3, 1, 2]

    def test_building_a_filter_does_no_work(self):
        tested = []
        src = I.iterator([1, 2, 3, 4])
        f = I.filter(src, lambda x: tested.append(x) or x > 2)
        assert tested == [] and I.to_list(src) == [1, 2, 3, 4]
        src.reset()
        assert f.next() == 3 and tested == [1, 2, 3]
        assert I.to_list(f) == [4]
        f.reset()
        assert I.to_list(f) == [3, 4]
        assert I.filter(I.iterator([1, 3]), lambda x: x > 9).has_next() is False
