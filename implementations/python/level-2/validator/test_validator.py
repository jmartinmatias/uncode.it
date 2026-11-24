"""
Test suite for validator primitive - Composable Validation Chains
"""

import pytest
import asyncio
from typing import Any
from validator import (
    validator, validate, and_validators, or_validators, map_validator,
    async_validator, validate_async, validate_all_errors, validate_all,
    min_length, max_length, is_positive, is_non_empty, matches_pattern,
    Ok, Err, ValidationError
)

class TestBasicValidator:
    """Test basic validator creation and usage."""
    
    def test_should_pass_when_predicate_returns_true(self):
        is_even = validator(lambda x: x % 2 == 0, "must be even")
        result = is_even(4)
        assert result.is_ok()
        assert result.unwrap() == 4
    
    def test_should_fail_when_predicate_returns_false(self):
        is_even = validator(lambda x: x % 2 == 0, "must be even")
        result = is_even(5)
        assert result.is_err()
        assert result.unwrap_err() == "must be even"
    
    @pytest.mark.parametrize("value,expected_valid", [
        (2, True), (4, True), (6, True),
        (1, False), (3, False), (5, False)
    ])
    def test_should_validate_even_numbers_correctly(self, value, expected_valid):
        is_even = validator(lambda x: x % 2 == 0, "must be even")
        result = is_even(value)
        assert result.is_ok() == expected_valid
    
    def test_should_preserve_original_value_on_success(self):
        identity_validator = validator(lambda x: True, "never fails")
        test_object = {"complex": "data"}
        result = identity_validator(test_object)
        assert result.is_ok()
        assert result.unwrap() is test_object

class TestValidateFunction:
    """Test the validate function with multiple validators."""
    
    def test_should_pass_when_all_validators_succeed(self):
        is_positive = validator(lambda x: x > 0, "must be positive")
        is_small = validator(lambda x: x < 100, "must be small")
        
        result = validate(50, is_positive, is_small)
        assert result.is_ok()
        assert result.unwrap() == 50
    
    def test_should_fail_on_first_validator_failure(self):
        is_positive = validator(lambda x: x > 0, "must be positive")
        is_small = validator(lambda x: x < 100, "must be small")
        
        result = validate(-5, is_positive, is_small)
        assert result.is_err()
        assert result.unwrap_err() == "must be positive"
    
    def test_should_fail_on_second_validator_failure(self):
        is_positive = validator(lambda x: x > 0, "must be positive")
        is_small = validator(lambda x: x < 100, "must be small")
        
        result = validate(150, is_positive, is_small)
        assert result.is_err()
        assert result.unwrap_err() == "must be small"
    
    def test_should_work_with_no_validators(self):
        result = validate(42)
        assert result.is_ok()
        assert result.unwrap() == 42
    
    def test_should_work_with_single_validator(self):
        is_positive = validator(lambda x: x > 0, "must be positive")
        result = validate(10, is_positive)
        assert result.is_ok()
        assert result.unwrap() == 10

class TestAndValidators:
    """Test combining validators with AND logic."""
    
    def test_should_pass_when_both_validators_succeed(self):
        is_positive = validator(lambda x: x > 0, "must be positive")
        is_even = validator(lambda x: x % 2 == 0, "must be even")
        
        combined = and_validators(is_positive, is_even)
        result = combined(4)
        assert result.is_ok()
        assert result.unwrap() == 4
    
    def test_should_fail_when_first_validator_fails(self):
        is_positive = validator(lambda x: x > 0, "must be positive")
        is_even = validator(lambda x: x % 2 == 0, "must be even")
        
        combined = and_validators(is_positive, is_even)
        result = combined(-2)
        assert result.is_err()
        assert result.unwrap_err() == "must be positive"
    
    def test_should_fail_when_second_validator_fails(self):
        is_positive = validator(lambda x: x > 0, "must be positive")
        is_even = validator(lambda x: x % 2 == 0, "must be even")
        
        combined = and_validators(is_positive, is_even)
        result = combined(3)
        assert result.is_err()
        assert result.unwrap_err() == "must be even"
    
    def test_should_work_with_multiple_validators(self):
        v1 = validator(lambda x: x > 0, "positive")
        v2 = validator(lambda x: x < 100, "small")
        v3 = validator(lambda x: x % 2 == 0, "even")
        
        combined = and_validators(v1, v2, v3)
        result = combined(50)
        assert result.is_ok()

class TestOrValidators:
    """Test combining validators with OR logic."""
    
    def test_should_pass_when_first_validator_succeeds(self):
        is_negative = validator(lambda x: x < 0, "must be negative")
        is_positive = validator(lambda x: x > 0, "must be positive")
        
        combined = or_validators(is_negative, is_positive)
        result = combined(5)
        assert result.is_ok()
        assert result.unwrap() == 5
    
    def test_should_pass_when_second_validator_succeeds(self):
        is_negative = validator(lambda x: x < 0, "must be negative")
        is_positive = validator(lambda x: x > 0, "must be positive")
        
        combined = or_validators(is_negative, is_positive)
        result = combined(-3)
        assert result.is_ok()
        assert result.unwrap() == -3
    
    def test_should_fail_when_all_validators_fail(self):
        is_negative = validator(lambda x: x < 0, "must be negative")
        is_large = validator(lambda x: x > 100, "must be large")
        
        combined = or_validators(is_negative, is_large)
        result = combined(50)
        assert result.is_err()
        assert "All validators failed" in result.unwrap_err()
    
    def test_should_combine_error_messages_when_all_fail(self):
        v1 = validator(lambda x: False, "error1")
        v2 = validator(lambda x: False, "error2")
        
        combined = or_validators(v1, v2)
        result = combined(42)
        assert result.is_err()
        error_msg = result.unwrap_err()
        assert "error1" in error_msg
        assert "error2" in error_msg

class TestMapValidator:
    """Test transforming values after validation."""
    
    def test_should_transform_value_when_validation_succeeds(self):
        is_numeric_string = validator(lambda s: s.isdigit(), "must be numeric")
        parse_int = map_validator(is_numeric_string, int)
        
        result = parse_int("42")
        assert result.is_ok()
        assert result.unwrap() == 42
        assert isinstance(result.unwrap(), int)
    
    def test_should_not_transform_when_validation_fails(self):
        is_numeric_string = validator(lambda s: s.isdigit(), "must be numeric")
        parse_int = map_validator(is_numeric_string, int)
        
        result = parse_int("abc")
        assert result.is_err()
        assert result.unwrap_err() == "must be numeric"
    
    def test_should_chain_transformations(self):
        is_string = validator(lambda x: isinstance(x, str), "must be string")
        to_upper = map_validator(is_string, str.upper)
        add_exclamation = map_validator(to_upper, lambda s: s + "!")
        
        result = add_exclamation("hello")
        assert result.is_ok()
        assert result.unwrap() == "HELLO!"

class TestAsyncValidator:
    """Test async validation functionality."""
    
    @pytest.mark.asyncio
    async def test_should_pass_async_validation(self):
        async def async_positive(x):
            await asyncio.sleep(0.001)  # Simulate async work
            return x > 0
        
        async_validator_fn = async_validator(async_positive, "must be positive")
        result = await async_validator_fn(5)
        assert result.is_ok()
        assert result.unwrap() == 5
    
    @pytest.mark.asyncio
    async def test_should_fail_async_validation(self):
        async def async_positive(x):
            await asyncio.sleep(0.001)
            return x > 0
        
        async_validator_fn = async_validator(async_positive, "must be positive")
        result = await async_validator_fn(-3)
        assert result.is_err()
        assert result.unwrap_err() == "must be positive"
    
    @pytest.mark.asyncio
    async def test_should_handle_async_validation_exception(self):
        async def failing_predicate(x):
            raise ValueError("Database connection failed")
        
        async_validator_fn = async_validator(failing_predicate, "validation failed")
        result = await async_validator_fn(42)
        assert result.is_err()
        assert "Database connection failed" in result.unwrap_err()
    
    @pytest.mark.asyncio
    async def test_should_validate_multiple_async_validators(self):
        async def async_positive(x):
            await asyncio.sleep(0.001)
            return x > 0
        
        async def async_even(x):
            await asyncio.sleep(0.001)
            return x % 2 == 0
        
        v1 = async_validator(async_positive, "must be positive")
        v2 = async_validator(async_even, "must be even")
        
        result = await validate_async(4, v1, v2)
        assert result.is_ok()
        assert result.unwrap() == 4

class TestValidateAllErrors:
    """Test collecting all validation errors."""
    
    def test_should_collect_all_errors_when_multiple_fail(self):
        v1 = validator(lambda x: x > 0, "must be positive")
        v2 = validator(lambda x: x % 2 == 0, "must be even")
        v3 = validator(lambda x: x < 10, "must be small")
        
        result = validate_all_errors(-3, v1, v2, v3)
        assert result.is_err()
        error_msg = result.unwrap_err()
        assert "must be positive" in error_msg
        assert "must be even" in error_msg
        # Third validator shouldn't be checked for -3
    
    def test_should_pass_when_all_validators_succeed(self):
        v1 = validator(lambda x: x > 0, "must be positive")
        v2 = validator(lambda x: x < 100, "must be small")
        
        result = validate_all_errors(50, v1, v2)
        assert result.is_ok()
        assert result.unwrap() == 50
    
    def test_should_separate_multiple_errors_correctly(self):
        v1 = validator(lambda x: False, "error one")
        v2 = validator(lambda x: False, "error two")
        v3 = validator(lambda x: False, "error three")
        
        result = validate_all_errors(42, v1, v2, v3)
        assert result.is_err()
        errors = result.unwrap_err().split("; ")
        assert len(errors) == 3
        assert "error one" in errors
        assert "error two" in errors
        assert "error three" in errors

class TestCommonValidators:
    """Test built-in common validators."""
    
    @pytest.mark.parametrize("string,min_len,expected", [
        ("hello", 3, True),
        ("hi", 3, False),
        ("", 1, False),
        ("exact", 5, True)
    ])
    def test_min_length_validator(self, string, min_len, expected):
        validator_fn = min_length(min_len)
        result = validator_fn(string)
        assert result.is_ok() == expected
    
    @pytest.mark.parametrize("string,max_len,expected", [
        ("hi", 5, True),
        ("toolong", 3, False),
        ("", 0, True),
        ("exact", 5, True)
    ])
    def test_max_length_validator(self, string, max_len, expected):
        validator_fn = max_length(max_len)
        result = validator_fn(string)
        assert result.is_ok() == expected
    
    @pytest.mark.parametrize("number,expected", [
        (5, True), (0, False), (-3, False), (0.1, True)
    ])
    def test_is_positive_validator(self, number, expected):
        validator_fn = is_positive()
        result = validator_fn(number)
        assert result.is_ok() == expected
    
    @pytest.mark.parametrize("string,expected", [
        ("hello", True), ("", False), ("   ", False), (" a ", True)
    ])
    def test_is_non_empty_validator(self, string, expected):
        validator_fn = is_non_empty()
        result = validator_fn(string)
        assert result.is_ok() == expected
    
    def test_matches_pattern_validator(self):
        email_pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        email_validator = matches_pattern(email_pattern)
        
        assert email_validator("test@example.com").is_ok()
        assert email_validator("invalid-email").is_err()

class TestComplexScenarios:
    """Test complex real-world validation scenarios."""
    
    def test_user_registration_validation(self):
        """Test validating user registration data."""
        username_validator = and_validators(
            min_length(3),
            max_length(20),
            matches_pattern(r'^[a-zA-Z0-9_]+$')
        )
        
        password_validator = and_validators(
            min_length(8),
            matches_pattern(r'.*[A-Z].*'),  # At least one uppercase
            matches_pattern(r'.*[0-9].*')   # At least one digit
        )
        
        # Valid registration
        assert username_validator("user_123").is_ok()
        assert password_validator("Password1").is_ok()
        
        # Invalid cases
        assert username_validator("us").is_err()  # Too short
        assert username_validator("user@invalid").is_err()  # Invalid chars
        assert password_validator("password").is_err()  # No uppercase/number
    
    def test_nested_object_validation(self):
        """Test validating nested object structures."""
        def validate_person(person_dict):
            name_result = validate(
                person_dict.get("name", ""),
                is_non_empty(),
                min_length(2)
            )
            if name_result.is_err():
                return name_result
            
            age_result = validate(
                person_dict.get("age", 0),
                is_positive(),
                validator(lambda x: x < 150, "unrealistic age")
            )
            if age_result.is_err():
                return age_result
            
            return Ok(person_dict)
        
        valid_person = {"name": "Alice", "age": 30}
        invalid_person_name = {"name": "", "age": 30}
        invalid_person_age = {"name": "Bob", "age": -5}
        
        assert validate_person(valid_person).is_ok()
        assert validate_person(invalid_person_name).is_err()
        assert validate_person(invalid_person_age).is_err()
    
    def test_array_validation(self):
        """Test validating arrays of values."""
        def validate_number_array(numbers):
            for i, num in enumerate(numbers):
                result = validate(num, is_positive())
                if result.is_err():
                    return Err(f"Element {i}: {result.unwrap_err()}")
            return Ok(numbers)
        
        valid_array = [1, 2, 3, 4, 5]
        invalid_array = [1, 2, -3, 4, 5]
        
        assert validate_number_array(valid_array).is_ok()
        
        result = validate_number_array(invalid_array)
        assert result.is_err()
        assert "Element 2" in result.unwrap_err()
    
    def test_conditional_validation(self):
        """Test conditional validation based on other fields."""
        def validate_order(order_dict):
            order_type = order_dict.get("type")
            
            if order_type == "express":
                # Express orders need phone number
                phone_result = validate(
                    order_dict.get("phone", ""),
                    is_non_empty(),
                    matches_pattern(r'^\+?[0-9\s\-\(\)]{10,}$')
                )
                if phone_result.is_err():
                    return Err(f"Phone required for express: {phone_result.unwrap_err()}")
            
            # All orders need valid email
            email_result = validate(
                order_dict.get("email", ""),
                is_non_empty(),
                matches_pattern(r'^[^@]+@[^@]+\.[^@]+$')
            )
            if email_result.is_err():
                return email_result
            
            return Ok(order_dict)
        
        regular_order = {"type": "regular", "email": "test@example.com"}
        express_order_valid = {
            "type": "express", 
            "email": "test@example.com",
            "phone": "+1234567890"
        }
        express_order_invalid = {"type": "express", "email": "test@example.com"}
        
        assert validate_order(regular_order).is_ok()
        assert validate_order(express_order_valid).is_ok()
        assert validate_order(express_order_invalid).is_err()

class TestResultTypes:
    """Test Result type behaviors."""
    
    def test_ok_result_properties(self):
        result = Ok(42)
        assert result.is_ok()
        assert not result.is_err()
        assert result.unwrap() == 42
        
        with pytest.raises(ValueError, match="unwrap_err on Ok"):
            result.unwrap_err()
    
    def test_err_result_properties(self):
        result = Err("error message")
        assert not result.is_ok()
        assert result.is_err()
        assert result.unwrap_err() == "error message"
        
        with pytest.raises(ValueError, match="unwrap on Err"):
            result.unwrap()
    
    def test_result_immutability(self):
        """Results should be immutable/frozen."""
        result = Ok(42)
        with pytest.raises(Exception):  # Frozen dataclass
            result.value = 99

class TestEdgeCases:
    """Test edge cases and error conditions."""
    
    def test_validator_with_none_values(self):
        not_none = validator(lambda x: x is not None, "cannot be None")
        
        assert not_none(42).is_ok()
        assert not_none(0).is_ok()
        assert not_none("").is_ok()
        assert not_none(None).is_err()
    
    def test_empty_validator_combinations(self):
        # Empty and_validators should pass everything
        empty_and = and_validators()
        assert empty_and(42).is_ok()
        
        # Empty or_validators should fail everything
        empty_or = or_validators()
        result = empty_or(42)
        assert result.is_err()
    
    def test_validator_exception_handling(self):
        """Test handling exceptions in predicate functions."""
        def throwing_predicate(x):
            if x == "throw":
                raise ValueError("Intentional error")
            return True
        
        # Validators should let exceptions bubble up
        throwing_validator = validator(throwing_predicate, "error")
        assert throwing_validator("normal").is_ok()
        
        with pytest.raises(ValueError, match="Intentional error"):
            throwing_validator("throw")

class TestProvedRules:
    """Rules proved in Lean (validator section of proofs/lean/Uncode/Level2.lean), about a model.

    These tests hold this code to them. Python has the stop-at-first-error mode, `and`, `or`
    and `map`; the collect-all form with a list of messages is not built here.
    """

    A = staticmethod(validator(lambda x: x > 0, "positive"))
    B = staticmethod(validator(lambda x: x % 2 == 0, "even"))
    C = staticmethod(validator(lambda x: x < 100, "under 100"))
    INPUTS = [-3, -2, 0, 1, 2, 50, 101, 200]
    PASS = staticmethod(lambda x: Ok(x))

    def test_and_can_be_bracketed_either_way(self):
        for x in self.INPUTS:
            left = and_validators(and_validators(self.A, self.B), self.C)(x)
            right = and_validators(self.A, and_validators(self.B, self.C))(x)
            assert left == right == validate(x, self.A, self.B, self.C)

    def test_the_always_pass_validator_changes_nothing(self):
        for x in self.INPUTS:
            assert and_validators(self.PASS, self.A)(x) == self.A(x) == and_validators(self.A, self.PASS)(x)
            assert validate(x) == Ok(x)

    def test_the_first_failure_wins_and_nothing_after_it_runs(self):
        calls = []
        spy = validator(lambda x: calls.append(x) or True, "never")
        assert validate(-3, self.A, spy, self.B) == Err("positive")
        assert calls == []

    def test_and_passes_exactly_when_both_pass(self):
        for x in self.INPUTS:
            both = self.A(x).is_ok() and self.B(x).is_ok()
            assert and_validators(self.A, self.B)(x).is_ok() == both

    def test_or_can_be_bracketed_either_way_on_pass_or_fail(self):
        for x in self.INPUTS:
            left = or_validators(or_validators(self.A, self.B), self.C)(x)
            right = or_validators(self.A, or_validators(self.B, self.C))(x)
            assert left.is_ok() == right.is_ok() == any(v(x).is_ok() for v in (self.A, self.B, self.C))

    def test_or_first_pass_wins_and_the_second_is_not_run(self):
        calls = []
        spy = validator(lambda x: calls.append(x) or True, "never")
        assert or_validators(self.A, spy)(5) == Ok(5)
        assert calls == []

    def test_or_keeps_every_message_when_both_fail(self):
        failed = or_validators(self.A, self.B)(-3)
        assert failed.is_err()
        assert "positive" in failed.unwrap_err() and "even" in failed.unwrap_err()

    def test_map_identity_and_a_failure_passes_through(self):
        for x in self.INPUTS:
            assert map_validator(self.A, lambda v: v)(x) == self.A(x)
        calls = []
        assert map_validator(self.A, calls.append)(-1) == Err("positive")
        assert calls == []

    def test_the_two_modes_agree_on_pass_or_fail(self):
        for x in self.INPUTS:
            assert validate(x, self.A, self.B, self.C).is_ok() == validate_all_errors(x, self.A, self.B, self.C).is_ok()

    def test_the_first_error_is_the_first_one_collected(self):
        for x in self.INPUTS:
            first = validate(x, self.A, self.B, self.C)
            if first.is_err():
                assert validate_all_errors(x, self.A, self.B, self.C).unwrap_err().split("; ")[0] == first.unwrap_err()

    def test_an_async_check_in_the_plain_validator_is_refused_not_passed_unchecked(self):
        async def is_positive_later(x):
            return x > 0

        v = validator(is_positive_later, "positive")
        with pytest.raises(TypeError):
            v(-5)

    # The parts added on 24 Nov 2026 so that every language has both modes

    def test_collect_all_gives_one_message_per_failing_validator_in_order(self):
        vs = (self.A, self.B, self.C)
        for x in self.INPUTS:
            want = [v(x).unwrap_err() for v in vs if v(x).is_err()]
            out = validate_all(x, *vs)
            assert out == (Err(want) if want else Ok(x))

    def test_collect_all_looks_at_every_validator_once_and_no_validators_pass(self):
        calls = []
        spy = validator(lambda x: calls.append(x) or False, "m")
        assert validate_all(1, spy, spy, spy) == Err(["m", "m", "m"])
        assert calls == [1, 1, 1]
        assert validate_all(7) == Ok(7)

    def test_the_two_modes_agree_and_the_first_error_is_the_first_collected_as_a_list(self):
        vs = (self.A, self.B, self.C)
        for x in self.INPUTS:
            first, every = validate(x, *vs), validate_all(x, *vs)
            assert first.is_ok() == every.is_ok()
            if first.is_err():
                assert every.unwrap_err()[0] == first.unwrap_err()

    def test_a_message_holding_the_separator_stays_one_message(self):
        odd = validator(lambda x: False, "a; b")
        assert validate_all(1, odd, self.B) == Err(["a; b", "even"])

    def test_the_message_can_depend_on_the_value(self):
        short = validator(lambda s: len(s) > 3, lambda s: f'"{s}" too short')
        assert short("ab") == Err('"ab" too short')
        assert short("abcd") == Ok("abcd")
        assert validate_all("ab", short) == Err(['"ab" too short'])
