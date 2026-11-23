"""
Tests for merge primitive.
"""

import pytest
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import merge, merge_with


class TestMergeObjects:
    """Tests for merging dicts (objects)."""

    def test_should_merge_two_flat_dicts(self):
        """Should combine keys from both dicts."""
        result = merge({'a': 1}, {'b': 2})
        assert result == {'a': 1, 'b': 2}

    def test_should_right_win_on_conflict(self):
        """Right value wins when both dicts have same key."""
        result = merge({'a': 1}, {'a': 2})
        assert result == {'a': 2}

    def test_should_deep_merge_nested_objects(self):
        """Should recursively merge nested dicts."""
        result = merge({'x': {'y': 1}}, {'x': {'z': 2}})
        assert result == {'x': {'y': 1, 'z': 2}}

    def test_should_replace_arrays_within_objects(self):
        """Arrays within objects should be replaced, not merged."""
        result = merge({'tags': [1, 2]}, {'tags': [3, 4]})
        assert result == {'tags': [3, 4]}  # Replaced, not [1, 2, 3, 4]

    def test_should_not_mutate_inputs(self):
        """Should not mutate original inputs."""
        a = {'x': {'y': 1}}
        b = {'x': {'z': 2}}
        merge(a, b)
        assert a == {'x': {'y': 1}}
        assert b == {'x': {'z': 2}}

    def test_should_handle_three_or_more_dicts(self):
        """Should merge multiple dicts left-to-right."""
        result = merge({'a': 1}, {'b': 2}, {'c': 3})
        assert result == {'a': 1, 'b': 2, 'c': 3}

    def test_should_apply_merges_left_to_right(self):
        """Left-to-right application: merge(a, b, c) = merge(merge(a, b), c)."""
        result = merge({'a': 1}, {'a': 2}, {'a': 3})
        assert result == {'a': 3}  # Last wins

    def test_should_skip_none_inputs(self):
        """None inputs should be treated as empty (skipped)."""
        result = merge({'a': 1}, None, {'b': 2})
        assert result == {'a': 1, 'b': 2}

    def test_should_handle_deeply_nested_merge(self):
        """Should handle multiple levels of nesting."""
        a = {'x': {'y': {'z': 1, 'w': 2}}}
        b = {'x': {'y': {'z': 99, 'v': 3}}}
        result = merge(a, b)
        assert result == {'x': {'y': {'z': 99, 'w': 2, 'v': 3}}}

    def test_should_return_copy_when_only_one_valid_input(self):
        """Should return deep copy when only one non-None input."""
        original = {'a': [1, 2]}
        result = merge(original, None)
        result['a'].append(3)
        assert original == {'a': [1, 2]}  # Not mutated


class TestMergeLists:
    """Tests for merging lists (arrays)."""

    def test_should_concatenate_two_lists(self):
        """Should concatenate lists preserving order."""
        result = merge([1, 2], [3, 4])
        assert result == [1, 2, 3, 4]

    def test_should_preserve_element_order(self):
        """First list comes first in result."""
        result = merge([10, 20], [30, 40])
        assert result == [10, 20, 30, 40]

    def test_should_concatenate_multiple_lists(self):
        """Should concatenate three or more lists."""
        result = merge([1], [2], [3])
        assert result == [1, 2, 3]

    def test_should_handle_empty_list(self):
        """Should handle empty list in merge."""
        assert merge([], [1, 2]) == [1, 2]
        assert merge([1, 2], []) == [1, 2]


class TestMergeCurried:
    """Tests for curried merge form."""

    def test_should_return_function_with_single_argument(self):
        """Single argument returns a curried function."""
        merge_with_a = merge({'a': 1})
        assert callable(merge_with_a)

    def test_should_merge_when_curried_function_called(self):
        """Curried function should merge when called with second argument."""
        merge_defaults = merge({'debug': False, 'timeout': 30})
        result = merge_defaults({'debug': True, 'name': 'test'})
        assert result == {'debug': True, 'timeout': 30, 'name': 'test'}

    def test_curried_should_not_mutate_first_argument(self):
        """Curried capture should not mutate the original first argument."""
        defaults = {'a': 1, 'nested': {'x': 1}}
        merger = merge(defaults)
        merger({'nested': {'y': 2}})
        assert defaults == {'a': 1, 'nested': {'x': 1}}


class TestMergeTypeErrors:
    """Tests for type mismatch handling."""

    def test_should_raise_type_error_for_dict_and_list(self):
        """Should raise TypeError when merging dict with list."""
        with pytest.raises(TypeError):
            merge({'a': 1}, [1, 2])

    def test_should_raise_type_error_for_list_and_dict(self):
        """Should raise TypeError when merging list with dict."""
        with pytest.raises(TypeError):
            merge([1, 2], {'a': 1})


class TestMergeWith:
    """Tests for merge_with custom strategy."""

    def test_should_use_custom_strategy_on_conflict(self):
        """Should call strategy function on key conflicts."""
        keep_max = merge_with(lambda a, b, k: max(a, b))
        result = keep_max({'score': 10, 'level': 2}, {'score': 5, 'level': 3})
        assert result == {'score': 10, 'level': 3}

    def test_should_add_missing_keys_without_strategy(self):
        """Keys only in second dict should be added directly."""
        always_left = merge_with(lambda a, b, k: a)
        result = always_left({'a': 1}, {'a': 99, 'b': 2})
        assert result == {'a': 1, 'b': 2}

    def test_should_pass_key_to_strategy(self):
        """Should pass the key name to strategy function."""
        captured_keys = []
        def capture(a, b, k):
            captured_keys.append(k)
            return b

        merge_with(capture)({'x': 1, 'y': 2}, {'x': 10, 'y': 20})
        assert set(captured_keys) == {'x', 'y'}


class TestProvedRules:
    """Spec S13 to S16: the rules proved in Lean (23 Nov 2026)."""

    def test_s13_the_result_shares_nothing_with_the_inputs(self):
        a = {"keep": {"x": 1}, "list": [1, 2]}
        b = {"other": {"y": 2}, "arr": [{"z": 1}]}
        r = merge(a, b)
        r["keep"]["x"] = 99
        r["other"]["y"] = 99
        r["arr"][0]["z"] = 99
        r["list"].append(3)
        assert a == {"keep": {"x": 1}, "list": [1, 2]}
        assert b == {"other": {"y": 2}, "arr": [{"z": 1}]}
        items = [{"n": 1}]
        joined = merge(items, [{"n": 2}])
        joined[0]["n"] = 99
        assert items == [{"n": 1}]

    def test_s14_deep_merge_runs_left_to_right_and_the_grouping_matters(self):
        A, B, C = {"k": {"x": 1}}, {"k": 5}, {"k": {"y": 2}}
        assert merge(A, B, C) == {"k": {"y": 2}}
        assert merge(merge(A, B), C) == {"k": {"y": 2}}
        assert merge(A, merge(B, C)) == {"k": {"x": 1, "y": 2}}

    @pytest.mark.parametrize("a,b", [(1, 2), ("a", "b"), ((1, 2), (3,)), ({"a": 1}, 5)])
    def test_s15_plain_values_are_refused(self, a, b):
        with pytest.raises(TypeError):
            merge(a, b)

    def test_s16_with_no_key_in_common_the_order_does_not_matter(self):
        assert merge({"a": 1}, {"b": 2}) == merge({"b": 2}, {"a": 1}) == {"a": 1, "b": 2}
