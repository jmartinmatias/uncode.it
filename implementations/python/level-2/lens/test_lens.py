"""
Comprehensive test suite for lens primitive.
"""

import pytest
from collections import namedtuple
from . import lens, get, set, modify, compose, attr_lens, key_lens, index_lens


# Test data structures
User = namedtuple('User', ['name', 'age', 'address'])
Address = namedtuple('Address', ['street', 'city', 'zipcode'])


class TestBasicLensOperations:
    """Test core lens functionality."""
    
    def test_should_create_lens_with_getter_and_setter(self):
        """Test basic lens creation."""
        x_lens = lens(lambda obj: obj['x'], lambda obj, val: {**obj, 'x': val})
        assert x_lens.getter({'x': 42}) == 42
        assert x_lens.setter({'x': 42}, 100) == {'x': 100}
    
    def test_should_get_value_through_lens(self):
        """Test get operation."""
        data = {'name': 'Alice', 'age': 30}
        name_lens = lens(lambda obj: obj['name'], lambda obj, val: {**obj, 'name': val})
        
        result = get(name_lens, data)
        assert result == 'Alice'
    
    def test_should_set_value_through_lens_immutably(self):
        """Test immutable set operation."""
        original = {'name': 'Alice', 'age': 30}
        name_lens = lens(lambda obj: obj['name'], lambda obj, val: {**obj, 'name': val})
        
        result = set(name_lens, original, 'Bob')
        
        assert result == {'name': 'Bob', 'age': 30}
        assert original == {'name': 'Alice', 'age': 30}  # Original unchanged
    
    def test_should_modify_value_through_lens_immutably(self):
        """Test immutable modify operation."""
        original = {'count': 5}
        count_lens = lens(lambda obj: obj['count'], lambda obj, val: {**obj, 'count': val})
        
        result = modify(count_lens, original, lambda x: x * 2)
        
        assert result == {'count': 10}
        assert original == {'count': 5}  # Original unchanged


class TestLensComposition:
    """Test lens composition for nested access."""
    
    def test_should_compose_lenses_for_nested_dict_access(self):
        """Test composing lenses for nested dictionary access."""
        data = {
            'user': {
                'profile': {
                    'name': 'Alice'
                }
            }
        }
        
        user_lens = key_lens('user')
        profile_lens = key_lens('profile')
        name_lens = key_lens('name')
        
        user_profile_lens = compose(user_lens, profile_lens)
        full_path_lens = compose(user_profile_lens, name_lens)
        
        assert get(full_path_lens, data) == 'Alice'
    
    def test_should_set_through_composed_lens(self):
        """Test setting through composed lenses."""
        original = {
            'user': {
                'profile': {
                    'name': 'Alice',
                    'age': 30
                }
            }
        }
        
        user_lens = key_lens('user')
        profile_lens = key_lens('profile') 
        name_lens = key_lens('name')
        
        composed_lens = compose(compose(user_lens, profile_lens), name_lens)
        result = set(composed_lens, original, 'Bob')
        
        expected = {
            'user': {
                'profile': {
                    'name': 'Bob',
                    'age': 30
                }
            }
        }
        assert result == expected
        assert original['user']['profile']['name'] == 'Alice'  # Original unchanged
    
    def test_should_modify_through_composed_lens(self):
        """Test modifying through composed lenses."""
        original = {
            'stats': {
                'count': 5
            }
        }
        
        stats_lens = key_lens('stats')
        count_lens = key_lens('count')
        composed_lens = compose(stats_lens, count_lens)
        
        result = modify(composed_lens, original, lambda x: x + 1)
        
        expected = {
            'stats': {
                'count': 6
            }
        }
        assert result == expected


class TestConvenienceLenses:
    """Test convenience lens creators."""
    
    def test_should_create_key_lens_for_dict_access(self):
        """Test key_lens for dictionary access."""
        data = {'x': 42, 'y': 'hello'}
        x_lens = key_lens('x')
        
        assert get(x_lens, data) == 42
        assert set(x_lens, data, 100) == {'x': 100, 'y': 'hello'}
    
    def test_should_create_index_lens_for_list_access(self):
        """Test index_lens for list access."""
        data = [10, 20, 30, 40]
        first_lens = index_lens(0)
        last_lens = index_lens(-1)
        
        assert get(first_lens, data) == 10
        assert get(last_lens, data) == 40
        assert set(first_lens, data, 999) == [999, 20, 30, 40]
    
    def test_should_create_attr_lens_for_object_access(self):
        """Test attr_lens for object attribute access."""
        user = User('Alice', 30, Address('123 Main St', 'Boston', '02101'))
        name_lens = attr_lens('name')
        
        assert get(name_lens, user) == 'Alice'
        modified = set(name_lens, user, 'Bob')
        assert modified.name == 'Bob'
        assert modified.age == 30  # Other fields preserved


class TestComplexScenarios:
    """Test complex lens usage scenarios."""
    
    def test_should_handle_deep_nesting_with_multiple_compositions(self):
        """Test deeply nested access through multiple lens compositions."""
        data = {
            'app': {
                'user': {
                    'settings': {
                        'preferences': {
                            'theme': 'dark'
                        }
                    }
                }
            }
        }
        
        app_lens = key_lens('app')
        user_lens = key_lens('user')
        settings_lens = key_lens('settings')
        preferences_lens = key_lens('preferences')
        theme_lens = key_lens('theme')
        
        # Chain compositions
        deep_lens = compose(
            compose(
                compose(
                    compose(app_lens, user_lens), 
                    settings_lens
                ), 
                preferences_lens
            ), 
            theme_lens
        )
        
        assert get(deep_lens, data) == 'dark'
        result = set(deep_lens, data, 'light')
        assert result['app']['user']['settings']['preferences']['theme'] == 'light'
    
    def test_should_chain_multiple_modifications(self):
        """Test chaining multiple modify operations."""
        data = {'counters': {'a': 1, 'b': 2, 'c': 3}}
        
        counters_lens = key_lens('counters')
        a_lens = key_lens('a')
        b_lens = key_lens('b')
        
        counter_a_lens = compose(counters_lens, a_lens)
        counter_b_lens = compose(counters_lens, b_lens)
        
        # Chain modifications
        step1 = modify(counter_a_lens, data, lambda x: x * 10)
        step2 = modify(counter_b_lens, step1, lambda x: x * 10)
        
        expected = {'counters': {'a': 10, 'b': 20, 'c': 3}}
        assert step2 == expected
    
    def test_should_handle_heterogeneous_data_structures(self):
        """Test lenses with mixed data types (dict, list, object)."""
        class Config:
            def __init__(self, items):
                self.items = items
        
        data = {
            'config': Config([
                {'name': 'setting1', 'value': 42},
                {'name': 'setting2', 'value': 'hello'}
            ])
        }
        
        config_lens = key_lens('config')
        items_lens = attr_lens('items')
        first_item_lens = index_lens(0)
        value_lens = key_lens('value')
        
        # Compose mixed access patterns
        deep_lens = compose(
            compose(
                compose(config_lens, items_lens),
                first_item_lens
            ),
            value_lens
        )
        
        assert get(deep_lens, data) == 42
        result = set(deep_lens, data, 999)
        assert result['config'].items[0]['value'] == 999


class TestEdgeCases:
    """Test edge cases and error conditions."""
    
    def test_should_handle_empty_dict(self):
        """Test lens with empty dictionary."""
        empty_dict = {}
        x_lens = lens(
            lambda obj: obj.get('x', None),
            lambda obj, val: {**obj, 'x': val}
        )
        
        assert get(x_lens, empty_dict) is None
        assert set(x_lens, empty_dict, 42) == {'x': 42}
    
    def test_should_handle_none_values(self):
        """Test lens operations with None values."""
        data = {'value': None}
        value_lens = key_lens('value')
        
        assert get(value_lens, data) is None
        assert set(value_lens, data, 'not none') == {'value': 'not none'}
        assert modify(value_lens, data, lambda x: 'modified' if x is None else x) == {'value': 'modified'}
    
    def test_should_handle_missing_keys_gracefully(self):
        """Test lens behavior with missing dictionary keys."""
        data = {'a': 1}
        
        # Safe lens that handles missing keys
        safe_lens = lens(
            lambda obj: obj.get('missing', 'default'),
            lambda obj, val: {**obj, 'missing': val}
        )
        
        assert get(safe_lens, data) == 'default'
        result = set(safe_lens, data, 'value')
        assert result == {'a': 1, 'missing': 'value'}
    
    def test_should_preserve_object_type_in_immutable_updates(self):
        """Test that lens operations preserve original object types."""
        user = User('Alice', 30, None)
        name_lens = attr_lens('name')
        
        updated = set(name_lens, user, 'Bob')
        assert isinstance(updated, User)
        assert updated.name == 'Bob'
        assert updated.age == 30


class TestPerformanceAndMemory:
    """Test performance characteristics."""
    
    def test_should_not_mutate_nested_objects_accidentally(self):
        """Test that nested objects are properly copied."""
        nested_data = {
            'outer': {
                'inner': {
                    'value': 42,
                    'list': [1, 2, 3]
                }
            }
        }
        
        outer_lens = key_lens('outer')
        inner_lens = key_lens('inner')
        value_lens = key_lens('value')
        
        composed_lens = compose(compose(outer_lens, inner_lens), value_lens)
        result = set(composed_lens, nested_data, 999)
        
        # Original should be completely unchanged
        assert nested_data['outer']['inner']['value'] == 42
        assert result['outer']['inner']['value'] == 999
        
        # Lists should also be preserved
        assert nested_data['outer']['inner']['list'] is not result['outer']['inner']['list']
    
    def test_should_work_with_large_data_structures(self):
        """Test lens operations on larger data structures."""
        large_dict = {f'key_{i}': i for i in range(1000)}
        large_dict['target'] = 'original'
        
        target_lens = key_lens('target')
        result = set(target_lens, large_dict, 'modified')
        
        assert result['target'] == 'modified'
        assert len(result) == 1001
        assert all(result[f'key_{i}'] == i for i in range(1000))


class TestFunctionalPatterns:
    """Test functional programming patterns with lenses."""
    
    def test_should_support_lens_reuse_across_different_objects(self):
        """Test that lenses can be reused with different objects."""
        name_lens = key_lens('name')
        
        person1 = {'name': 'Alice', 'age': 30}
        person2 = {'name': 'Bob', 'age': 25}
        
        assert get(name_lens, person1) == 'Alice'
        assert get(name_lens, person2) == 'Bob'
        
        updated1 = set(name_lens, person1, 'Alice Updated')
        updated2 = set(name_lens, person2, 'Bob Updated')
        
        assert updated1['name'] == 'Alice Updated'
        assert updated2['name'] == 'Bob Updated'
    
    def test_should_compose_lenses_in_different_orders(self):
        """Test that lens composition works with different ordering."""
        data = {
            'section1': {'items': [10, 20, 30]},
            'section2': {'items': [40, 50, 60]}
        }
        
        section1_lens = key_lens('section1')
        section2_lens = key_lens('section2')
        items_lens = key_lens('items')
        first_lens = index_lens(0)
        
        path1 = compose(compose(section1_lens, items_lens), first_lens)
        path2 = compose(compose(section2_lens, items_lens), first_lens)
        
        assert get(path1, data) == 10
        assert get(path2, data) == 40
    
    def test_should_support_transform_chains(self):
        """Test chaining transformations through modify."""
        data = {'counter': 1}
        counter_lens = key_lens('counter')
        
        # Chain multiple transformations
        result = data
        transforms = [
            lambda x: x + 1,
            lambda x: x * 2, 
            lambda x: x - 1,
            lambda x: x ** 2
        ]
        
        for transform in transforms:
            result = modify(counter_lens, result, transform)
        
        # (((1 + 1) * 2) - 1) ** 2 = (3) ** 2 = 9
        assert result['counter'] == 9
        assert data['counter'] == 1  # Original unchanged


@pytest.mark.parametrize("initial_value,transform_fn,expected", [
    (0, lambda x: x + 1, 1),
    (10, lambda x: x * 2, 20),
    ("hello", lambda x: x.upper(), "HELLO"),
    ([1, 2], lambda x: x + [3], [1, 2, 3]),
    ({'a': 1}, lambda x: {**x, 'b': 2}, {'a': 1, 'b': 2}),
])
def test_parametrized_modify_operations(initial_value, transform_fn, expected):
    """Test modify operation with various data types and transformations."""
    data = {'value': initial_value}
    value_lens = key_lens('value')
    
    result = modify(value_lens, data, transform_fn)
    assert result['value'] == expected


@pytest.mark.parametrize("lens_type,data,key_or_attr,expected", [
    ("key", {'x': 42}, 'x', 42),
    ("key", {'name': 'Alice'}, 'name', 'Alice'),
    ("index", [10, 20, 30], 0, 10),
    ("index", [10, 20, 30], -1, 30),
])
def test_parametrized_convenience_lenses(lens_type, data, key_or_attr, expected):
    """Test convenience lens creators with various inputs."""
    if lens_type == "key":
        test_lens = key_lens(key_or_attr)
    elif lens_type == "index":
        test_lens = index_lens(key_or_attr)
    
    assert get(test_lens, data) == expected

class TestProvedRules:
    """Rules proved in Lean (lens section of proofs/lean/Uncode/Level2.lean), about a model.
    These tests hold this code to them; they do not prove the code."""

    WHOLE = {'x': 1, 'y': 2, 'in': {'a': 3, 'b': 4}}

    def lenses(self):
        return [key_lens('x'), compose(key_lens('in'), key_lens('a'))]

    def test_the_three_lens_laws(self):
        for l in self.lenses():
            w = self.WHOLE
            assert get(l, set(l, w, 9)) == 9                       # read back what was set
            assert set(l, w, get(l, w)) == w                       # setting what is there changes nothing
            assert set(l, set(l, w, 7), 9) == set(l, w, 9)         # the second set wins

    def test_modify(self):
        deep, w = self.lenses()[1], self.WHOLE
        f, g = (lambda v: v + 1), (lambda v: v * 10)
        assert get(deep, modify(deep, w, f)) == f(get(deep, w))
        assert modify(deep, w, lambda v: v) == w
        assert modify(deep, modify(deep, w, f), g) == modify(deep, w, lambda v: g(f(v)))
        assert set(deep, w, 5) == modify(deep, w, lambda _: 5)

    def test_setting_one_field_leaves_the_others_and_the_original(self):
        deep, w = self.lenses()[1], self.WHOLE
        after = set(deep, w, 99)
        assert after['x'] == 1 and after['y'] == 2 and after['in']['b'] == 4
        assert w == {'x': 1, 'y': 2, 'in': {'a': 3, 'b': 4}} and after is not w

    def test_composition_reads_through_and_is_associative(self):
        q = {'p': self.WHOLE}
        left = compose(compose(key_lens('p'), key_lens('in')), key_lens('a'))
        right = compose(key_lens('p'), compose(key_lens('in'), key_lens('a')))
        assert get(left, q) == get(right, q) == 3 and set(left, q, 8) == set(right, q, 8)

    def test_a_position_inside_the_list(self):
        arr = [10, 20, 30]
        for i in range(3):
            out = set(index_lens(i), arr, 99)
            assert get(index_lens(i), out) == 99 and len(out) == 3
            assert all(out[j] == arr[j] for j in range(3) if j != i)
        assert arr == [10, 20, 30]

    def test_outside_the_list_a_set_is_refused(self):
        with pytest.raises(IndexError):
            set(index_lens(5), [1, 2], 9)

    def test_a_dict_holding_something_that_cannot_be_copied(self):
        import threading
        lock = threading.Lock()
        w = {'x': 1, 'lock': lock}
        out = set(key_lens('x'), w, 2)
        assert out['x'] == 2 and out['lock'] is lock and w['x'] == 1

    def test_the_custom_lens_of_scenario_s11_breaks_the_first_law(self):
        l = lens(lambda s: len(s['items']), lambda s, v: {**s, 'count': v})
        assert get(l, set(l, {'items': [1, 2, 3]}, 10)) == 3
