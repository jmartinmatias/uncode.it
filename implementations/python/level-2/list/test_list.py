"""
Comprehensive test suite for the list primitive.

Tests all spec-defined behaviors, laws, and edge cases.
30+ scenarios covering Nil/Cons, all operations, structural sharing, and laws.
"""

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    FList,
    Nil,
    Cons,
    NIL,
    nil,
    cons,
    is_empty,
    head,
    tail,
    length,
    append,
    reverse,
    map,
    filter,
    fold,
    equals,
    from_python,
    to_python,
    take,
    drop,
    flat_map,
)


# Helpers
def lst(*args):
    """Shorthand to create a functional list from args."""
    return from_python(args)


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------

class TestConstruction:
    def test_nil_creates_empty_list(self):
        assert isinstance(nil(), Nil)

    def test_nil_singleton(self):
        assert nil() is NIL

    def test_cons_creates_list(self):
        node = cons(1, nil())
        assert isinstance(node, Cons)
        assert node.head == 1
        assert isinstance(node.tail, Nil)

    def test_cons_chaining(self):
        lst_val = cons(1, cons(2, cons(3, nil())))
        assert head(lst_val) == 1

    def test_from_python_empty(self):
        result = from_python([])
        assert is_empty(result)

    def test_from_python_integers(self):
        result = from_python([1, 2, 3])
        assert to_python(result) == [1, 2, 3]

    def test_from_python_strings(self):
        result = from_python("abc")
        assert to_python(result) == ["a", "b", "c"]

    def test_from_python_mixed_types(self):
        result = from_python([1, "two", 3.0, None])
        assert to_python(result) == [1, "two", 3.0, None]

    def test_cons_is_immutable(self):
        node = cons(1, nil())
        with pytest.raises((AttributeError, TypeError)):
            node.head = 99  # type: ignore


# ---------------------------------------------------------------------------
# is_empty / head / tail
# ---------------------------------------------------------------------------

class TestBasicOps:
    def test_is_empty_nil(self):
        assert is_empty(nil()) is True

    def test_is_empty_cons(self):
        assert is_empty(cons(1, nil())) is False

    def test_head_single_element(self):
        assert head(lst(42)) == 42

    def test_head_multiple_elements(self):
        assert head(lst(1, 2, 3)) == 1

    def test_head_empty_raises(self):
        with pytest.raises(ValueError, match="empty"):
            head(nil())

    def test_tail_single_element_returns_nil(self):
        result = tail(lst(42))
        assert is_empty(result)

    def test_tail_multiple_elements(self):
        result = tail(lst(1, 2, 3))
        assert to_python(result) == [2, 3]

    def test_tail_empty_raises(self):
        with pytest.raises(ValueError, match="empty"):
            tail(nil())

    def test_tail_structural_sharing(self):
        """tail should reuse existing structure, not copy"""
        original = lst(1, 2, 3)
        t = tail(original)
        # The tail should be the exact same Cons object as the original's tail
        assert t is original.tail  # type: ignore


# ---------------------------------------------------------------------------
# length
# ---------------------------------------------------------------------------

class TestLength:
    def test_length_empty(self):
        assert length(nil()) == 0

    def test_length_single(self):
        assert length(lst(42)) == 1

    def test_length_multiple(self):
        assert length(lst(1, 2, 3, 4, 5)) == 5

    def test_length_preserves_structure_law(self):
        """length(append(l1, l2)) === length(l1) + length(l2)"""
        l1 = lst(1, 2, 3)
        l2 = lst(4, 5)
        assert length(append(l1, l2)) == length(l1) + length(l2)


# ---------------------------------------------------------------------------
# append
# ---------------------------------------------------------------------------

class TestAppend:
    def test_append_two_lists(self):
        result = append(lst(1, 2), lst(3, 4))
        assert to_python(result) == [1, 2, 3, 4]

    def test_append_empty_left_identity(self):
        """append(nil(), lst) === lst"""
        l = lst(1, 2, 3)
        assert equals(append(nil(), l), l)

    def test_append_empty_right_identity(self):
        """append(lst, nil()) === lst"""
        l = lst(1, 2, 3)
        assert equals(append(l, nil()), l)

    def test_append_structural_sharing_right(self):
        """The right list is shared (not copied) in the result"""
        right = lst(3, 4, 5)
        result = append(lst(1, 2), right)
        # Walk to end of result and check it's the same Cons as right
        node = result
        for _ in range(2):
            node = node.tail  # type: ignore
        assert node is right

    def test_append_associativity(self):
        """append(append(l1, l2), l3) === append(l1, append(l2, l3))"""
        l1 = lst(1, 2)
        l2 = lst(3, 4)
        l3 = lst(5, 6)
        left = append(append(l1, l2), l3)
        right = append(l1, append(l2, l3))
        assert equals(left, right)

    def test_append_empty_with_empty(self):
        assert is_empty(append(nil(), nil()))


# ---------------------------------------------------------------------------
# reverse
# ---------------------------------------------------------------------------

class TestReverse:
    def test_reverse_basic(self):
        result = reverse(lst(1, 2, 3))
        assert to_python(result) == [3, 2, 1]

    def test_reverse_empty(self):
        assert is_empty(reverse(nil()))

    def test_reverse_single(self):
        result = reverse(lst(42))
        assert to_python(result) == [42]

    def test_reverse_twice_law(self):
        """reverse(reverse(lst)) === lst"""
        l = lst(1, 2, 3, 4, 5)
        assert equals(reverse(reverse(l)), l)

    def test_reverse_preserves_length(self):
        l = lst(1, 2, 3)
        assert length(reverse(l)) == length(l)


# ---------------------------------------------------------------------------
# map
# ---------------------------------------------------------------------------

class TestMap:
    def test_map_basic(self):
        result = map(lst(1, 2, 3), lambda x: x * 2)
        assert to_python(result) == [2, 4, 6]

    def test_map_empty(self):
        result = map(nil(), lambda x: x * 2)
        assert is_empty(result)

    def test_map_identity_law(self):
        """map(lst, identity) === lst"""
        l = lst(1, 2, 3)
        assert equals(map(l, lambda x: x), l)

    def test_map_composition_law(self):
        """map(map(lst, f), g) === map(lst, compose(g, f))"""
        l = lst(1, 2, 3)
        double = lambda x: x * 2
        add_one = lambda x: x + 1
        chained = map(map(l, double), add_one)
        composed = map(l, lambda x: add_one(double(x)))
        assert equals(chained, composed)

    def test_map_string_transform(self):
        result = map(lst("a", "b", "c"), str.upper)
        assert to_python(result) == ["A", "B", "C"]

    def test_map_preserves_length(self):
        l = lst(1, 2, 3, 4, 5)
        assert length(map(l, lambda x: x * 10)) == length(l)

    def test_map_chaining(self):
        l = lst(1, 2, 3)
        result = map(map(map(l, lambda x: x + 1), lambda x: x * 2), lambda x: x - 1)
        # (1+1)*2-1=3, (2+1)*2-1=5, (3+1)*2-1=7
        assert to_python(result) == [3, 5, 7]


# ---------------------------------------------------------------------------
# filter
# ---------------------------------------------------------------------------

class TestFilter:
    def test_filter_basic(self):
        result = filter(lst(1, 2, 3, 4), lambda x: x > 2)
        assert to_python(result) == [3, 4]

    def test_filter_empty(self):
        result = filter(nil(), lambda x: x > 0)
        assert is_empty(result)

    def test_filter_none_pass(self):
        result = filter(lst(1, 2, 3), lambda x: x > 10)
        assert is_empty(result)

    def test_filter_all_pass(self):
        l = lst(1, 2, 3)
        result = filter(l, lambda x: True)
        assert equals(result, l)

    def test_filter_even_numbers(self):
        result = filter(lst(1, 2, 3, 4, 5, 6), lambda x: x % 2 == 0)
        assert to_python(result) == [2, 4, 6]

    def test_filter_preserves_order(self):
        result = filter(lst(5, 1, 4, 2, 3), lambda x: x > 2)
        assert to_python(result) == [5, 4, 3]


# ---------------------------------------------------------------------------
# fold
# ---------------------------------------------------------------------------

class TestFold:
    def test_fold_sum(self):
        result = fold(lst(1, 2, 3), 0, lambda acc, x: acc + x)
        assert result == 6

    def test_fold_product(self):
        result = fold(lst(1, 2, 3, 4), 1, lambda acc, x: acc * x)
        assert result == 24

    def test_fold_empty_returns_initial(self):
        result = fold(nil(), 99, lambda acc, x: acc + x)
        assert result == 99

    def test_fold_left_associativity(self):
        """fold is left-associative: ((init op x1) op x2) op x3
        With init="" and fn=(acc,x)=>(acc+x):
          step1: ("" + "a") = "(a)"
          step2: ("(a)" + "b") = "((a)b)"
          step3: ("((a)b)" + "c") = "(((a)b)c)"
        """
        result = fold(lst("a", "b", "c"), "", lambda acc, x: f"({acc}{x})")
        assert result == "(((a)b)c)"

    def test_fold_build_list(self):
        """Use fold to build a reversed list"""
        result = fold(lst(1, 2, 3), [], lambda acc, x: [x] + acc)
        assert result == [3, 2, 1]

    def test_fold_max(self):
        result = fold(lst(3, 1, 4, 1, 5, 9, 2, 6), float('-inf'),
                      lambda acc, x: x if x > acc else acc)
        assert result == 9


# ---------------------------------------------------------------------------
# equals
# ---------------------------------------------------------------------------

class TestEquals:
    def test_equals_same_lists(self):
        assert equals(lst(1, 2, 3), lst(1, 2, 3)) is True

    def test_equals_different_elements(self):
        assert equals(lst(1, 2, 3), lst(1, 2, 4)) is False

    def test_equals_different_lengths(self):
        assert equals(lst(1, 2), lst(1, 2, 3)) is False

    def test_equals_two_empty(self):
        assert equals(nil(), nil()) is True

    def test_equals_one_empty(self):
        assert equals(nil(), lst(1)) is False
        assert equals(lst(1), nil()) is False

    def test_equals_custom_eq_fn(self):
        abs_eq = lambda a, b: abs(a) == abs(b)
        assert equals(lst(-1, -2, -3), lst(1, 2, 3), abs_eq) is True
        assert equals(lst(-1, -2, -3), lst(1, 2, 4), abs_eq) is False

    def test_equals_single_element(self):
        assert equals(lst(42), lst(42)) is True
        assert equals(lst(42), lst(99)) is False

    def test_equals_nested_lists(self):
        """Lists of lists"""
        inner1 = lst(1, 2)
        inner2 = lst(1, 2)
        outer1 = cons(inner1, nil())
        outer2 = cons(inner2, nil())
        # Default equality on FList objects (they're dataclasses so equality is structural)
        assert equals(outer1, outer2) is True


# ---------------------------------------------------------------------------
# take / drop
# ---------------------------------------------------------------------------

class TestTakeDrop:
    def test_take_basic(self):
        result = take(lst(1, 2, 3, 4), 2)
        assert to_python(result) == [1, 2]

    def test_take_zero(self):
        result = take(lst(1, 2, 3), 0)
        assert is_empty(result)

    def test_take_more_than_length(self):
        result = take(lst(1, 2), 5)
        assert to_python(result) == [1, 2]

    def test_take_empty(self):
        result = take(nil(), 3)
        assert is_empty(result)

    def test_drop_basic(self):
        result = drop(lst(1, 2, 3, 4), 2)
        assert to_python(result) == [3, 4]

    def test_drop_zero(self):
        result = drop(lst(1, 2, 3), 0)
        assert to_python(result) == [1, 2, 3]

    def test_drop_all(self):
        result = drop(lst(1, 2, 3), 3)
        assert is_empty(result)

    def test_drop_more_than_length(self):
        result = drop(lst(1, 2), 5)
        assert is_empty(result)

    def test_drop_structural_sharing(self):
        """drop should reuse existing tail structure"""
        l = lst(1, 2, 3, 4)
        result = drop(l, 2)
        # The result should be the same Cons as what's at position 2
        expected_node = l.tail.tail  # type: ignore
        assert result is expected_node

    def test_take_drop_composition(self):
        """take(n) + drop(n) should reconstruct the list"""
        l = lst(1, 2, 3, 4, 5)
        n = 3
        taken = take(l, n)
        dropped = drop(l, n)
        reconstructed = append(taken, dropped)
        assert equals(reconstructed, l)


# ---------------------------------------------------------------------------
# flat_map
# ---------------------------------------------------------------------------

class TestFlatMap:
    def test_flat_map_basic(self):
        result = flat_map(lst(1, 2, 3), lambda x: lst(x, x * 10))
        assert to_python(result) == [1, 10, 2, 20, 3, 30]

    def test_flat_map_empty_outer(self):
        result = flat_map(nil(), lambda x: lst(x, x))
        assert is_empty(result)

    def test_flat_map_returns_empty_inner(self):
        result = flat_map(lst(1, 2, 3), lambda x: nil())
        assert is_empty(result)

    def test_flat_map_filter_like(self):
        """flat_map can simulate filter"""
        result = flat_map(lst(1, 2, 3, 4, 5),
                          lambda x: lst(x) if x % 2 == 0 else nil())
        assert to_python(result) == [2, 4]


# ---------------------------------------------------------------------------
# Immutability
# ---------------------------------------------------------------------------

class TestImmutability:
    def test_map_does_not_mutate(self):
        l = lst(1, 2, 3)
        _ = map(l, lambda x: x * 2)
        assert to_python(l) == [1, 2, 3]

    def test_filter_does_not_mutate(self):
        l = lst(1, 2, 3, 4)
        _ = filter(l, lambda x: x > 2)
        assert to_python(l) == [1, 2, 3, 4]

    def test_append_does_not_mutate_inputs(self):
        l1 = lst(1, 2)
        l2 = lst(3, 4)
        _ = append(l1, l2)
        assert to_python(l1) == [1, 2]
        assert to_python(l2) == [3, 4]

    def test_reverse_does_not_mutate(self):
        l = lst(1, 2, 3)
        _ = reverse(l)
        assert to_python(l) == [1, 2, 3]


# ---------------------------------------------------------------------------
# Laws
# ---------------------------------------------------------------------------

class TestLaws:
    def test_functor_law_identity(self):
        """map(lst, identity) === lst"""
        l = lst(10, 20, 30)
        assert equals(map(l, lambda x: x), l)

    def test_functor_law_composition(self):
        """map(map(lst, f), g) === map(lst, g ∘ f)"""
        l = lst(1, 2, 3)
        f = lambda x: x * 2
        g = lambda x: x + 100
        assert equals(map(map(l, f), g), map(l, lambda x: g(f(x))))

    def test_append_nil_right_identity(self):
        """append(lst, nil()) === lst"""
        l = lst(1, 2, 3)
        assert equals(append(l, nil()), l)

    def test_append_nil_left_identity(self):
        """append(nil(), lst) === lst"""
        l = lst(1, 2, 3)
        assert equals(append(nil(), l), l)

    def test_length_append_law(self):
        """length(append(l1, l2)) === length(l1) + length(l2)"""
        for sizes in [(0, 0), (1, 0), (0, 3), (2, 3), (5, 5)]:
            l1 = from_python(range(sizes[0]))
            l2 = from_python(range(sizes[1]))
            assert length(append(l1, l2)) == sizes[0] + sizes[1]

    def test_reverse_involution(self):
        """reverse(reverse(lst)) === lst"""
        l = lst(1, 2, 3, 4, 5)
        assert equals(reverse(reverse(l)), l)


class TestProvedRules:
    """Rules proved in Lean (list section of proofs/lean/Uncode/Level2.lean), about a model.
    These tests hold this code to them; they do not prove the code."""

    @staticmethod
    def L(n, start=0):
        return from_python(range(start, start + n))

    def test_cons_head_tail_and_length_fit_together(self):
        for n in range(7):
            l = self.L(n)
            c = cons(99, l)
            assert head(c) == 99 and equals(tail(c), l) and length(c) == n + 1
            assert is_empty(l) == (length(l) == 0)
            if n:
                assert equals(cons(head(l), tail(l)), l)

    def test_map_laws_and_sizes(self):
        f, g = (lambda x: x + 1), (lambda x: x * 3)
        for n in range(7):
            l = self.L(n)
            assert equals(map(map(l, f), g), map(l, lambda x: g(f(x)))) and equals(map(l, lambda x: x), l)
            assert length(map(l, f)) == n and length(filter(l, lambda x: x % 2 == 0)) <= n

    def test_append_laws(self):
        for a in range(5):
            for b in range(5):
                for c in range(4):
                    x, y, z = self.L(a), self.L(b, 10), self.L(c, 20)
                    assert equals(append(append(x, y), z), append(x, append(y, z)))
                    assert length(append(x, y)) == a + b
                    assert to_python(append(x, y)) == to_python(x) + to_python(y)
        assert equals(append(self.L(3), nil()), self.L(3)) and equals(append(nil(), self.L(3)), self.L(3))

    def test_reverse_and_fold_laws(self):
        f = lambda acc, x: acc + str(x)
        for a in range(6):
            for b in range(6):
                x, y = self.L(a), self.L(b, 10)
                assert equals(reverse(reverse(x)), x) and length(reverse(x)) == a
                assert equals(reverse(append(x, y)), append(reverse(y), reverse(x)))
                assert fold(append(x, y), "", f) == fold(y, fold(x, "", f), f)
                assert fold(x, 0, lambda n, _: n + 1) == a

    def test_equals(self):
        assert not equals(self.L(2), self.L(3)) and not equals(self.L(3), self.L(2))
        assert equals(from_python([1, float("nan")]), from_python([1, float("nan")]))   # a list equals itself
        nested = lambda: from_python([from_python([1, 2]), from_python([3])])
        assert equals(nested(), nested())
        assert not equals(nested(), from_python([from_python([1, 2]), from_python([4])]))

    def test_long_lists_compare_and_hash_without_running_out_of_stack(self):
        a, b = self.L(20000), self.L(20000)
        assert a == b and hash(a) == hash(b) and a != self.L(19999)
        assert equals(cons(a, nil()), cons(b, nil()))
        assert not (a == cons(-1, tail(a)))

    def test_a_count_that_is_not_a_whole_number(self):
        assert to_python(take(self.L(4), 2.5)) == [0, 1] and to_python(drop(self.L(4), 2.5)) == [2, 3]
        assert to_python(take(self.L(4), float("nan"))) == [] and to_python(drop(self.L(4), -1)) == [0, 1, 2, 3]
        assert to_python(take(self.L(5), 2)) + to_python(drop(self.L(5), 2)) == to_python(self.L(5))

    def test_a_list_cannot_be_written_into(self):
        l = self.L(3)
        with pytest.raises(Exception):
            l.head = 99
        assert to_python(l) == [0, 1, 2]
