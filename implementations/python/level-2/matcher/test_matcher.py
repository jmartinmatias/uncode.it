"""
Test suite for matcher primitive - Pattern Matching & Case Expressions
"""

import pytest
from matcher import (
    match, match_all, shape, MatchError, is_even, is_odd, is_positive, is_negative, is_zero,
    is_empty, is_none, is_truthy, is_falsy,
    Patterns
)

class TestBasicPatternMatching:
    """Test basic pattern matching functionality."""
    
    def test_should_match_exact_value(self):
        result = match(5).case_value(5, lambda x: "five").execute()
        assert result == "five"
    
    def test_should_not_match_different_value(self):
        result = match(5).case_value(3, lambda x: "three").execute()
        assert result is None
    
    def test_should_match_first_case_only(self):
        result = (match(5)
                 .case_value(5, lambda x: "first")
                 .case_value(5, lambda x: "second")
                 .execute())
        assert result == "first"
    
    def test_should_use_default_when_no_match(self):
        result = (match(5)
                 .case_value(3, lambda x: "three")
                 .default(lambda x: "default"))
        assert result == "default"
    
    @pytest.mark.parametrize("value,expected", [
        (1, "one"),
        (2, "two"),
        (3, "other")
    ])
    def test_should_match_multiple_values_with_default(self, value, expected):
        result = (match(value)
                 .case_value(1, lambda x: "one")
                 .case_value(2, lambda x: "two")
                 .default(lambda x: "other"))
        assert result == expected

class TestTypeMatching:
    """Test type-based pattern matching."""
    
    def test_should_match_string_type(self):
        result = match("hello").case_type(str, lambda s: s.upper()).execute()
        assert result == "HELLO"
    
    def test_should_match_int_type(self):
        result = match(42).case_type(int, lambda n: n * 2).execute()
        assert result == 84
    
    def test_should_not_match_wrong_type(self):
        result = match("hello").case_type(int, lambda n: n * 2).execute()
        assert result is None
    
    def test_should_match_multiple_types(self):
        def type_handler(x):
            if isinstance(x, str):
                return f"string: {x}"
            elif isinstance(x, int):
                return f"int: {x}"
            elif isinstance(x, list):
                return f"list: {len(x)}"
            return str(x)
        
        result1 = match("hello").case_type(str, type_handler).execute()
        result2 = match(42).case_type(int, type_handler).execute()
        result3 = match([1, 2, 3]).case_type(list, type_handler).execute()
        
        assert result1 == "string: hello"
        assert result2 == "int: 42"
        assert result3 == "list: 3"
    
    @pytest.mark.parametrize("value,expected_type", [
        ("text", str),
        (123, int),
        (3.14, float),
        ([1, 2, 3], list),
        ({"key": "value"}, dict),
        ((1, 2), tuple)
    ])
    def test_should_identify_types_correctly(self, value, expected_type):
        result = match(value).case_type(expected_type, lambda x: "matched").execute()
        assert result == "matched"

class TestPredicateMatching:
    """Test predicate-based pattern matching."""
    
    def test_should_match_with_lambda_predicate(self):
        result = match(10).case_when(lambda x: x > 5, lambda x: "big").execute()
        assert result == "big"
    
    def test_should_not_match_false_predicate(self):
        result = match(3).case_when(lambda x: x > 5, lambda x: "big").execute()
        assert result is None
    
    def test_should_work_with_multiple_predicates(self):
        result = (match(6)
                 .case_when(lambda x: x < 5, lambda x: "small")
                 .case_when(lambda x: x > 5, lambda x: "large")
                 .default(lambda x: "exactly five"))
        assert result == "large"
    
    def test_should_use_builtin_predicates(self):
        result1 = match(4).case_when(is_even, lambda x: "even").execute()
        result2 = match(5).case_when(is_odd, lambda x: "odd").execute()
        result3 = match(10).case_when(is_positive, lambda x: "positive").execute()
        result4 = match(-5).case_when(is_negative, lambda x: "negative").execute()
        result5 = match(0).case_when(is_zero, lambda x: "zero").execute()
        
        assert result1 == "even"
        assert result2 == "odd"
        assert result3 == "positive"
        assert result4 == "negative"
        assert result5 == "zero"

class TestContainerMatching:
    """Test matching with containers and membership."""
    
    def test_should_match_value_in_list(self):
        result = match(3).case_in([1, 2, 3, 4], lambda x: "in list").execute()
        assert result == "in list"
    
    def test_should_not_match_value_not_in_list(self):
        result = match(5).case_in([1, 2, 3, 4], lambda x: "in list").execute()
        assert result is None
    
    def test_should_match_with_set_membership(self):
        result = match("apple").case_in({"apple", "banana", "orange"}, lambda x: "fruit").execute()
        assert result == "fruit"
    
    def test_should_match_with_dict_keys(self):
        data = {"name": "Alice", "age": 30}
        result = match("name").case_in(data, lambda x: "key exists").execute()
        assert result == "key exists"
    
    def test_should_match_empty_containers(self):
        result1 = match([]).case_when(is_empty, lambda x: "empty list").execute()
        result2 = match("").case_when(is_empty, lambda x: "empty string").execute()
        result3 = match({}).case_when(is_empty, lambda x: "empty dict").execute()
        
        assert result1 == "empty list"
        assert result2 == "empty string"
        assert result3 == "empty dict"

class TestRangeMatching:
    """Test numeric range matching."""
    
    def test_should_match_value_in_inclusive_range(self):
        result = match(5).case_range(1, 10, lambda x: "single digit").execute()
        assert result == "single digit"
    
    def test_should_match_range_boundaries_inclusive(self):
        result1 = match(1).case_range(1, 10, lambda x: "in range").execute()
        result2 = match(10).case_range(1, 10, lambda x: "in range").execute()
        
        assert result1 == "in range"
        assert result2 == "in range"
    
    def test_should_not_match_range_boundaries_exclusive(self):
        result1 = match(1).case_range(1, 10, lambda x: "in range", inclusive=False).execute()
        result2 = match(10).case_range(1, 10, lambda x: "in range", inclusive=False).execute()
        
        assert result1 is None
        assert result2 is None
    
    def test_should_match_exclusive_range_interior(self):
        result = match(5).case_range(1, 10, lambda x: "in range", inclusive=False).execute()
        assert result == "in range"
    
    def test_should_work_with_float_ranges(self):
        result = match(3.5).case_range(1.0, 10.0, lambda x: "float range").execute()
        assert result == "float range"

class TestRegexMatching:
    """Test regex pattern matching."""
    
    def test_should_match_simple_regex(self):
        result = match("hello123").case_regex(r'hello\d+', lambda groups: "matched").execute()
        assert result == "matched"
    
    def test_should_not_match_non_matching_regex(self):
        result = match("hello").case_regex(r'\d+', lambda groups: "matched").execute()
        assert result is None
    
    def test_should_extract_regex_groups(self):
        result = match("user@domain.com").case_regex(r'(.+)@(.+)', lambda groups: groups[0]).execute()
        assert result == "user"
    
    def test_should_work_with_named_groups(self):
        email = "alice@example.com"
        
        # Extract the username part
        result = match(email).case_regex(r'(\w+)@', lambda groups: groups[0]).execute()
        assert result == "alice"
    
    def test_should_skip_regex_for_non_strings(self):
        result = match(123).case_regex(r'\d+', lambda groups: "matched").execute()
        assert result is None

class TestGuardConditions:
    """Test guard conditions in pattern matching."""
    
    def test_should_apply_guard_condition(self):
        # Match integers, but only if they're positive
        result = (match(5)
                 .case(int, lambda x: "positive int", guard=lambda x: x > 0)
                 .execute())
        assert result == "positive int"
    
    def test_should_fail_guard_condition(self):
        # Match integers, but only if they're positive
        result = (match(-5)
                 .case(int, lambda x: "positive int", guard=lambda x: x > 0)
                 .execute())
        assert result is None
    
    def test_should_use_multiple_guards(self):
        result = (match(6)
                 .case(int, lambda x: "small positive", guard=lambda x: 0 < x < 10)
                 .case(int, lambda x: "large positive", guard=lambda x: x >= 10)
                 .default(lambda x: "other"))
        assert result == "small positive"

class TestMultiValueMatching:
    """Test matching against multiple values."""
    
    def test_should_match_multiple_exact_values(self):
        result = match_all(1, "hello").case((1, "hello"), lambda x, y: f"{x}: {y}").execute()
        assert result == "1: hello"
    
    def test_should_match_multiple_types(self):
        result = match_all(42, "test").case((int, str), lambda x, y: "int and str").execute()
        assert result == "int and str"
    
    def test_should_not_match_partial_patterns(self):
        result = match_all(1, "hello").case((1, "world"), lambda x, y: "matched").execute()
        assert result is None
    
    def test_should_use_default_for_multiple_values(self):
        result = (match_all(1, 2, 3)
                 .case((1, 2, 4), lambda x, y, z: "matched")
                 .default(lambda x, y, z: f"default: {x}, {y}, {z}"))
        assert result == "default: 1, 2, 3"
    
    def test_should_handle_mixed_pattern_types(self):
        result = (match_all(5, "hello", [1, 2, 3])
                 .case((int, str, list), lambda x, y, z: f"types: {type(x).__name__}, {type(y).__name__}, {type(z).__name__}")
                 .execute())
        assert result == "types: int, str, list"

class TestBuiltinPredicates:
    """Test built-in predicate functions."""
    
    @pytest.mark.parametrize("value,predicate,expected", [
        (4, is_even, True),
        (5, is_even, False),
        (3, is_odd, True),
        (4, is_odd, False),
        (10, is_positive, True),
        (-5, is_positive, False),
        (-3, is_negative, True),
        (7, is_negative, False),
        (0, is_zero, True),
        (1, is_zero, False)
    ])
    def test_numeric_predicates(self, value, predicate, expected):
        result = predicate(value)
        assert result == expected
    
    @pytest.mark.parametrize("value,predicate,expected", [
        ([], is_empty, True),
        ([1, 2], is_empty, False),
        ("", is_empty, True),
        ("hello", is_empty, False),
        ({}, is_empty, True),
        ({"a": 1}, is_empty, False)
    ])
    def test_container_predicates(self, value, predicate, expected):
        result = predicate(value)
        assert result == expected
    
    @pytest.mark.parametrize("value,predicate,expected", [
        (None, is_none, True),
        (0, is_none, False),
        ("", is_none, False),
        (True, is_truthy, True),
        (False, is_truthy, False),
        (1, is_truthy, True),
        (0, is_truthy, False),
        ("hello", is_truthy, True),
        ("", is_truthy, False),
        ([], is_falsy, True),
        ([1], is_falsy, False)
    ])
    def test_boolean_predicates(self, value, predicate, expected):
        result = predicate(value)
        assert result == expected

class TestPatternsNamespace:
    """Test the Patterns utility namespace."""
    
    def test_any_of_pattern(self):
        pattern = Patterns.any_of(1, 2, 3)
        assert pattern(2) == True
        assert pattern(5) == False
    
    def test_none_of_pattern(self):
        pattern = Patterns.none_of(1, 2, 3)
        assert pattern(5) == True
        assert pattern(2) == False
    
    def test_instance_of_pattern(self):
        pattern = Patterns.instance_of(str, int)
        assert pattern("hello") == True
        assert pattern(42) == True
        assert pattern([1, 2, 3]) == False
    
    def test_length_pattern(self):
        pattern = Patterns.length(3)
        assert pattern([1, 2, 3]) == True
        assert pattern("abc") == True
        assert pattern([1, 2]) == False
    
    def test_length_between_pattern(self):
        pattern = Patterns.length_between(2, 5)
        assert pattern("hello") == True
        assert pattern("a") == False
        assert pattern("toolong") == False
    
    def test_string_patterns(self):
        starts = Patterns.starts_with("hello")
        ends = Patterns.ends_with("world")
        contains = Patterns.contains("test")
        
        assert starts("hello there") == True
        assert starts("hi there") == False
        assert ends("hello world") == True
        assert ends("hello universe") == False
        assert contains("this is a test") == True
        assert contains("this is ok") == False

class TestComplexScenarios:
    """Test complex real-world pattern matching scenarios."""
    
    def test_http_status_code_matching(self):
        def handle_status(code):
            return (match(code)
                   .case_range(200, 299, lambda c: f"Success: {c}")
                   .case_range(300, 399, lambda c: f"Redirect: {c}")
                   .case_range(400, 499, lambda c: f"Client Error: {c}")
                   .case_range(500, 599, lambda c: f"Server Error: {c}")
                   .default(lambda c: f"Unknown: {c}"))
        
        assert handle_status(200) == "Success: 200"
        assert handle_status(404) == "Client Error: 404"
        assert handle_status(500) == "Server Error: 500"
        assert handle_status(999) == "Unknown: 999"
    
    def test_data_validation_matching(self):
        def validate_user_input(data):
            return (match(data)
                   .case_type(dict, lambda d: "Processing user data")
                   .case_when(is_none, lambda d: "Missing data")
                   .case_when(is_empty, lambda d: "Empty data")
                   .default(lambda d: "Invalid data format"))
        
        assert validate_user_input({"name": "Alice"}) == "Processing user data"
        assert validate_user_input(None) == "Missing data"
        assert validate_user_input("") == "Empty data"
        assert validate_user_input("invalid") == "Invalid data format"
    
    def test_file_type_detection(self):
        def detect_file_type(filename):
            return (match(filename)
                   .case_regex(r'.*\.py$', lambda _: "Python file")
                   .case_regex(r'.*\.js$', lambda _: "JavaScript file")
                   .case_regex(r'.*\.html?$', lambda _: "HTML file")
                   .case_regex(r'.*\.(jpg|jpeg|png|gif)$', lambda _: "Image file")
                   .default(lambda _: "Unknown file type"))
        
        assert detect_file_type("script.py") == "Python file"
        assert detect_file_type("app.js") == "JavaScript file"
        assert detect_file_type("page.html") == "HTML file"
        assert detect_file_type("photo.jpg") == "Image file"
        assert detect_file_type("README.txt") == "Unknown file type"
    
    def test_calculator_operation_matching(self):
        def calculate(operation, a, b):
            return (match_all(operation, a, b)
                   .case(("+", int, int), lambda op, x, y: x + y)
                   .case(("-", int, int), lambda op, x, y: x - y)
                   .case(("*", int, int), lambda op, x, y: x * y)
                   .case(("/", int, int), lambda op, x, y: x / y if y != 0 else "Division by zero")
                   .default(lambda op, x, y: "Invalid operation"))
        
        assert calculate("+", 5, 3) == 8
        assert calculate("-", 5, 3) == 2
        assert calculate("*", 5, 3) == 15
        assert calculate("/", 6, 3) == 2.0
        assert calculate("/", 5, 0) == "Division by zero"
        assert calculate("^", 5, 3) == "Invalid operation"
    
    def test_nested_data_structure_matching(self):
        def process_response(response):
            return (match(response)
                   .case_when(lambda r: isinstance(r, dict) and "success" in r and r["success"], 
                             lambda r: f"Success: {r.get('data', 'No data')}")
                   .case_when(lambda r: isinstance(r, dict) and "error" in r,
                             lambda r: f"Error: {r['error']}")
                   .case_when(lambda r: isinstance(r, dict) and "status" in r and r["status"] == "pending",
                             lambda r: "Request pending")
                   .default(lambda r: "Unknown response format"))
        
        success_resp = {"success": True, "data": "user created"}
        error_resp = {"error": "validation failed"}
        pending_resp = {"status": "pending"}
        invalid_resp = "not a dict"
        
        assert process_response(success_resp) == "Success: user created"
        assert process_response(error_resp) == "Error: validation failed"
        assert process_response(pending_resp) == "Request pending"
        assert process_response(invalid_resp) == "Unknown response format"

class TestErrorHandling:
    """Test error handling and edge cases."""
    
    def test_should_raise_match_error_when_exhaustive(self):
        with pytest.raises(MatchError, match="No pattern matched value"):
            match(42).case_value(1, lambda x: "one").execute(exhaustive=True)
    
    def test_should_not_raise_error_when_not_exhaustive(self):
        result = match(42).case_value(1, lambda x: "one").execute(exhaustive=False)
        assert result is None
    
    def test_should_handle_exception_in_handler(self):
        def failing_handler(x):
            raise ValueError("Handler failed")
        
        with pytest.raises(ValueError, match="Handler failed"):
            match(5).case_value(5, failing_handler).execute()
    
    # matcher_a_failed_test_ends_the_match
    def test_should_handle_exception_in_predicate(self):
        def failing_predicate(x):
            raise ValueError("Predicate failed")
        
        # A test that fails lets its error out (changed 24 Nov 2026 at the owner's word:
        # it used to count as "does not fit", which hid bugs in tests).
        with pytest.raises(ValueError, match="Predicate failed"):
            match(5).case_when(failing_predicate, lambda x: "matched").execute()
    
    def test_should_handle_wrong_argument_count_in_multi_match(self):
        # Pattern and value count mismatch should not match
        result = match_all(1, 2).case((1,), lambda x: "matched").execute()
        assert result is None
        
        result = match_all(1).case((1, 2), lambda x, y: "matched").execute()
        assert result is None

class TestPerformanceAndEdgeCases:
    """Test performance considerations and edge cases."""
    
    def test_should_short_circuit_on_first_match(self):
        call_count = 0
        
        def counting_handler(x):
            nonlocal call_count
            call_count += 1
            return "matched"
        
        # Should only call the first handler
        result = (match(5)
                 .case_value(5, counting_handler)
                 .case_value(5, counting_handler)  # Should not be called
                 .execute())
        
        assert result == "matched"
        assert call_count == 1
    
    def test_should_handle_none_values_gracefully(self):
        result = (match(None)
                 .case_when(is_none, lambda x: "is none")
                 .case_type(str, lambda x: "is string")
                 .default(lambda x: "something else"))
        
        assert result == "is none"
    
    def test_should_work_with_large_case_lists(self):
        # Test with many cases to ensure performance is reasonable
        matcher = match(50)
        
        for i in range(100):
            if i != 50:
                matcher = matcher.case_value(i, lambda x: f"case {i}")
        
        result = matcher.case_value(50, lambda x: "found fifty").execute()
        assert result == "found fifty"
    
    def test_should_handle_complex_nested_structures(self):
        complex_data = {
            "users": [
                {"id": 1, "profile": {"name": "Alice", "active": True}},
                {"id": 2, "profile": {"name": "Bob", "active": False}}
            ]
        }
        
        def extract_active_users(data):
            return (match(data)
                   .case_when(lambda d: isinstance(d, dict) and "users" in d,
                             lambda d: [u for u in d["users"] if u.get("profile", {}).get("active", False)])
                   .default(lambda d: []))
        
        result = extract_active_users(complex_data)
        assert len(result) == 1
        assert result[0]["profile"]["name"] == "Alice"

class TestFluentAPIUsage:
    """Test the fluent API and method chaining."""
    
    def test_should_chain_different_case_types(self):
        result = (match("hello123")
                 .case_type(int, lambda x: "integer")
                 .case_regex(r'hello\d+', lambda groups: "hello with numbers")
                 .case_when(lambda x: len(x) > 10, lambda x: "long string")
                 .default(lambda x: "other"))
        
        assert result == "hello with numbers"
    
    def test_should_work_with_method_chaining_style(self):
        def process_input(value):
            return (match(value)
                   .case_type(str, lambda s: s.upper())
                   .case_type(int, lambda n: n * 2)
                   .case_type(list, lambda l: len(l))
                   .case_when(is_none, lambda x: "nothing")
                   .default(lambda x: str(x)))
        
        assert process_input("hello") == "HELLO"
        assert process_input(21) == 42
        assert process_input([1, 2, 3, 4]) == 4
        assert process_input(None) == "nothing"
        assert process_input(3.14) == "3.14"
    
    def test_should_support_inline_lambda_patterns(self):
        # Test with inline lambda functions
        result = (match({"status": "active", "count": 15})
                 .case_when(lambda d: d.get("status") == "active" and d.get("count", 0) > 10,
                           lambda d: "high activity")
                 .case_when(lambda d: d.get("status") == "active",
                           lambda d: "low activity")
                 .default(lambda d: "inactive"))
        
        assert result == "high activity"

class TestProvedRules:
    """Rules proved in Lean (matcher section of proofs/lean/Uncode/Level2.lean), about a model.
    These tests hold this code to them; they do not prove the code."""

    def test_the_first_case_that_fits_decides(self):
        run = lambda v, d: match(v).case(lambda x: x > 10, lambda x: 'big').case(lambda x: x > 0, lambda x: 'pos').case(lambda x: x > 10, lambda x: 'never').default(d)
        assert run(50, lambda x: 'd') == 'big' and run(5, lambda x: 'd') == 'pos' and run(50, lambda x: 'other default') == 'big'

    def test_nothing_fits(self):
        assert match(0).case(lambda x: x > 0, lambda x: 'pos').default(lambda x: 'zero') == 'zero'
        with pytest.raises(MatchError):
            match(0).case(lambda x: x > 0, lambda x: 'pos').execute(exhaustive=True)

    def test_a_value_pattern_fits_that_value_and_no_other(self):
        by_value = lambda v: match(v).case(5, lambda x: 'five').default(lambda x: 'no')
        assert by_value(5) == 'five' and by_value(6) == 'no' and by_value('5') == 'no'
        nan = float('nan')
        assert match(nan).case(float('nan'), lambda x: 'nan').default(lambda x: 'no') == 'nan'   # a value fits itself
        assert match(True).case(1, lambda x: 'one').default(lambda x: 'no') == 'no'              # a boolean is not a number
        assert match(1).case(True, lambda x: 'true').default(lambda x: 'no') == 'no'
        assert match(True).case(True, lambda x: 'true').default(lambda x: 'no') == 'true'

    def test_type_patterns_follow_level_0(self):
        assert match(True).case(int, lambda x: 'int').case(bool, lambda x: 'bool').default(lambda x: 'no') == 'bool'
        assert match(3).case(bool, lambda x: 'bool').case(int, lambda x: 'int').default(lambda x: 'no') == 'int'
        assert match(True).case(object, lambda x: 'anything').default(lambda x: 'no') == 'anything'

    def test_a_built_in_function_is_a_predicate_like_any_other(self):
        assert match(len).case(callable, lambda x: 'yes').default(lambda x: 'no') == 'yes'
        assert match([0, 1]).case(any, lambda x: 'yes').default(lambda x: 'no') == 'yes'
        assert match([0, 0]).case(any, lambda x: 'yes').default(lambda x: 'no') == 'no'

    def test_later_cases_change_nothing_decided_and_a_shadowed_case_never_decides(self):
        for v in (5, -5):
            base = match(v).case(lambda x: x > 0, lambda x: 'pos').case(lambda x: x < 0, lambda x: 'neg').default(lambda x: 'd')
            more = match(v).case(lambda x: x > 0, lambda x: 'pos').case(lambda x: x < 0, lambda x: 'neg').case(lambda x: True, lambda x: 'late').default(lambda x: 'd')
            assert base == more
        for v in (5, 6, -1):
            with_dead = match(v).case(lambda x: True, lambda x: 'all').case(5, lambda x: 'dead').default(lambda x: 'd')
            assert with_dead == match(v).case(lambda x: True, lambda x: 'all').default(lambda x: 'd')

    def test_a_test_or_guard_that_fails_lets_its_error_out(self):
        def bad(x):
            raise RuntimeError("bug in my test")

        with pytest.raises(RuntimeError):
            match(1).case(bad, lambda x: 'a').default(lambda x: 'fell through')
        with pytest.raises(RuntimeError):
            match(1).case(int, lambda x: 'a', guard=bad).default(lambda x: 'fell through')
        # ...but only if it is reached: an earlier case that fits still decides
        assert match(1).case(1, lambda x: 'one').case(bad, lambda x: 'a').default(lambda x: 'd') == 'one'
        # comparing with a literal never raises
        class Odd:
            def __eq__(self, other):
                raise TypeError("cannot compare")
        assert match(Odd()).case(5, lambda x: 'five').default(lambda x: 'no') == 'no'

    def test_tests_stop_at_the_first_fit(self):
        seen = []
        yes = lambda tag: (lambda x: seen.append(tag) or True)
        no = lambda tag: (lambda x: seen.append(tag) and False)
        assert match(1).case(no('a'), lambda x: 'a').case(yes('b'), lambda x: 'b').case(yes('c'), lambda x: 'c').default(lambda x: 'd') == 'b'
        assert seen == ['a', 'b']


class TestShapes:
    """Shapes (added 24 Nov 2026): a pattern for a value made of parts. The rules are proved
    in Lean (matcher_shape_* and matcher_record_shape_* in Level2.lean), about a model."""

    def test_a_list_shape_fits_a_list_of_the_same_length_item_by_item(self):
        pair = shape([str, int])
        assert pair(['a', 1]) and pair(('a', 1))
        assert not pair(['a', 'b']) and not pair(['a']) and not pair(['a', 1, 2]) and not pair('a1') and not pair(None)
        assert shape([])([]) and not shape([])([1])

    def test_a_shape_of_plain_values_fits_exactly_that_list(self):
        s = shape([1, 'x', float('nan')])
        assert s([1, 'x', float('nan')])
        assert not s([1, 'x', 0]) and not s([1, 'y', float('nan')]) and not s([1, 'x']) and not s([True, 'x', float('nan')])

    def test_a_record_shape_fits_when_every_named_key_fits_and_ignores_the_others(self):
        circle = shape({'kind': 'circle', 'r': (int, float)}) if False else shape({'kind': 'circle', 'r': lambda r: isinstance(r, (int, float)) and not isinstance(r, bool)})
        assert circle({'kind': 'circle', 'r': 2}) and circle({'kind': 'circle', 'r': 2, 'colour': 'red'})
        assert not circle({'kind': 'square', 'r': 2}) and not circle({'kind': 'circle'}) and not circle(None) and not circle(5)
        assert not circle({'kind': 'circle', 'r': True})

    def test_shapes_nest(self):
        s = shape({'at': [int, int], 'tags': [str], 'owner': {'name': str}})
        assert s({'at': [1, 2], 'tags': ['a'], 'owner': {'name': 'n', 'age': 3}})
        assert not s({'at': [1, 'x'], 'tags': ['a'], 'owner': {'name': 'n'}})
        assert not s({'at': [1, 2], 'tags': ['a'], 'owner': {}})

    def test_a_shape_is_a_test_like_any_other(self):
        run = lambda v: (match(v)
                         .case(shape({'kind': 'circle', 'r': int}), lambda x: 'circle')
                         .case(shape({'kind': str}), lambda x: 'some shape')
                         .case(shape([int, int]), lambda x: 'point')
                         .default(lambda x: 'other'))
        assert run({'kind': 'circle', 'r': 1}) == 'circle' and run({'kind': 'square'}) == 'some shape'
        assert run([1, 2]) == 'point' and run([1]) == 'other'

    def test_the_handler_gets_the_whole_value(self):
        value = {'kind': 'circle', 'r': 2}
        assert match(value).case(shape({'kind': 'circle'}), lambda v: v['r'] * 2).default(lambda v: 0) == 4
        assert value == {'kind': 'circle', 'r': 2}


def test_zero_is_neither_positive_nor_negative():
    # found by a mutation sweep (29 Nov 2026): no test looked at 0
    assert not is_negative(0) and not is_positive(0) and is_zero(0)
