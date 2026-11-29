"""
Tests for guard primitive.
"""

import pytest
import asyncio
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))
from __init__ import (
    guard, guard_async, GuardCondition, guard_not_none, guard_type, guard_range, guard_length
)


class TestGuard:
    """Tests for guard function."""

    def test_should_pass_when_all_conditions_are_met(self):
        """Should return success when all conditions pass."""
        conditions = [
            GuardCondition(lambda x: x > 0, "Must be positive"),
            GuardCondition(lambda x: x < 100, "Must be less than 100"),
            GuardCondition(lambda x: isinstance(x, int), "Must be integer")
        ]
        
        validator = guard(conditions)
        result = validator(50)
        
        assert result.ok is True
        assert result.value == 50
        assert result.errors == ()

    def test_should_fail_and_collect_multiple_errors(self):
        """Should collect ALL failing error messages, not short-circuit on first failure."""
        conditions = [
            GuardCondition(lambda x: x > 0, "Must be positive"),
            GuardCondition(lambda x: x < 100, "Must be less than 100"),
            GuardCondition(lambda x: isinstance(x, int), "Must be integer")
        ]
        
        validator = guard(conditions)
        result = validator(-150.5)  # Fails: negative and not integer, passes: < 100
        
        assert result.ok is False
        assert result.value is None
        assert len(result.errors) == 2
        assert "Must be positive" in result.errors
        assert "Must be integer" in result.errors

    def test_should_handle_partial_failures(self):
        """Should collect only the errors that fail."""
        conditions = [
            GuardCondition(lambda x: x > 0, "Must be positive"),
            GuardCondition(lambda x: x < 100, "Must be less than 100"),
            GuardCondition(lambda x: isinstance(x, int), "Must be integer")
        ]
        
        validator = guard(conditions)
        result = validator(150)  # Passes positive and integer, fails upper bound
        
        assert result.ok is False
        assert len(result.errors) == 1
        assert result.errors[0] == "Must be less than 100"

    def test_should_accept_dict_format_conditions(self):
        """Should accept conditions as dictionaries with 'check' and 'message' keys."""
        conditions = [
            {'check': lambda x: x > 0, 'message': "Must be positive"},
            {'check': lambda x: x < 100, 'message': "Must be less than 100"}
        ]
        
        validator = guard(conditions)
        result = validator(50)
        
        assert result.ok is True
        assert result.value == 50

    def test_should_handle_complex_validation_logic(self):
        """Should handle complex validation scenarios."""
        def is_valid_email(email):
            return isinstance(email, str) and '@' in email and '.' in email
        
        def is_not_disposable(email):
            disposable_domains = ['tempmail.com', '10minutemail.com']
            return not any(domain in email for domain in disposable_domains)
        
        conditions = [
            GuardCondition(is_valid_email, "Must be valid email format"),
            GuardCondition(is_not_disposable, "Cannot use disposable email"),
            GuardCondition(lambda x: len(x) <= 254, "Email too long")
        ]
        
        validator = guard(conditions)
        
        # Valid email
        result = validator("user@example.com")
        assert result.ok is True
        
        # Invalid format
        result = validator("notanemail")
        assert result.ok is False
        assert "Must be valid email format" in result.errors
        
        # Disposable email
        result = validator("user@tempmail.com")
        assert result.ok is False
        assert "Cannot use disposable email" in result.errors

    def test_should_handle_exceptions_in_check_functions(self):
        """Should gracefully handle exceptions raised by check functions."""
        conditions = [
            GuardCondition(lambda x: len(x) > 0, "Must not be empty"),  # Will fail for int
            GuardCondition(lambda x: x.startswith('a'), "Must start with 'a'")  # Will fail for int
        ]
        
        validator = guard(conditions)
        result = validator(123)  # int has no len() or startswith()
        
        assert result.ok is False
        assert len(result.errors) == 2
        assert all("check failed:" in error for error in result.errors)

    def test_should_work_with_different_data_types(self):
        """Should validate different types of data."""
        # User object validation
        def has_required_fields(user):
            required = ['name', 'email', 'age']
            return all(field in user for field in required)
        
        def is_adult(user):
            return user.get('age', 0) >= 18
        
        conditions = [
            GuardCondition(lambda x: isinstance(x, dict), "Must be a dict"),
            GuardCondition(has_required_fields, "Missing required fields"),
            GuardCondition(is_adult, "Must be 18 or older")
        ]
        
        validator = guard(conditions)
        
        # Valid user
        valid_user = {'name': 'Alice', 'email': 'alice@example.com', 'age': 25}
        result = validator(valid_user)
        assert result.ok is True
        
        # Invalid user (minor)
        minor_user = {'name': 'Bob', 'email': 'bob@example.com', 'age': 16}
        result = validator(minor_user)
        assert result.ok is False
        assert "Must be 18 or older" in result.errors

    def test_should_preserve_input_immutability(self):
        """Should not modify input data during validation."""
        original_list = [1, 2, 3]
        
        conditions = [
            GuardCondition(lambda x: len(x) >= 3, "Must have at least 3 items")
        ]
        
        validator = guard(conditions)
        result = validator(original_list)
        
        assert original_list == [1, 2, 3]  # Original unchanged
        assert result.value == [1, 2, 3]   # Result contains original


class TestGuardAsync:
    """Tests for guard_async function."""

    @pytest.mark.asyncio
    async def test_should_handle_async_conditions(self):
        """Should work with async validation functions."""
        async def check_uniqueness_async(value):
            await asyncio.sleep(0.001)  # Simulate DB lookup
            existing_values = ['taken1', 'taken2', 'taken3']
            return value not in existing_values
        
        async def check_length_async(value):
            await asyncio.sleep(0.001)  
            return len(value) >= 3
        
        conditions = [
            GuardCondition(check_length_async, "Must be at least 3 characters"),
            GuardCondition(check_uniqueness_async, "Must be unique")
        ]
        
        validator = guard_async(conditions)
        
        # Valid value
        result = await validator("newuser")
        assert result.ok is True
        assert result.value == "newuser"
        
        # Taken value
        result = await validator("taken1")
        assert result.ok is False
        assert "Must be unique" in result.errors

    @pytest.mark.asyncio
    async def test_should_handle_mixed_sync_and_async_conditions(self):
        """Should work with mixed sync and async conditions."""
        async def async_check(value):
            await asyncio.sleep(0.001)
            return value > 10
        
        def sync_check(value):
            return isinstance(value, int)
        
        conditions = [
            GuardCondition(sync_check, "Must be integer"),
            GuardCondition(async_check, "Must be greater than 10")
        ]
        
        validator = guard_async(conditions)
        
        result = await validator(15)
        assert result.ok is True
        assert result.value == 15
        
        result = await validator(5)
        assert result.ok is False
        assert "Must be greater than 10" in result.errors

    @pytest.mark.asyncio
    async def test_should_collect_all_async_errors(self):
        """Should collect all errors from async conditions."""
        async def fail1(value):
            await asyncio.sleep(0.001)
            return False
        
        async def fail2(value):
            await asyncio.sleep(0.001)
            return False
        
        def sync_pass(value):
            return True
        
        conditions = [
            GuardCondition(fail1, "Async error 1"),
            GuardCondition(fail2, "Async error 2"),
            GuardCondition(sync_pass, "Should pass")
        ]
        
        validator = guard_async(conditions)
        result = await validator("test")
        
        assert result.ok is False
        assert len(result.errors) == 2
        assert "Async error 1" in result.errors
        assert "Async error 2" in result.errors

    @pytest.mark.asyncio
    async def test_should_handle_async_exceptions(self):
        """Should handle exceptions in async check functions."""
        async def failing_check(value):
            await asyncio.sleep(0.001)
            raise ValueError("Async validation failed")
        
        conditions = [
            GuardCondition(failing_check, "Must pass async check")
        ]
        
        validator = guard_async(conditions)
        result = await validator("test")
        
        assert result.ok is False
        assert len(result.errors) == 1
        assert "Must pass async check (check failed:" in result.errors[0]


class TestGuardConvenienceFunctions:
    """Tests for convenience guard creation functions."""

    def test_guard_not_none(self):
        """Should create condition to check value is not None."""
        condition = guard_not_none()
        validator = guard([condition])
        
        assert validator("hello").ok is True
        assert validator(None).ok is False
        assert "Value must not be None" in validator(None).errors

    def test_guard_type(self):
        """Should create condition to check value type."""
        condition = guard_type(str)
        validator = guard([condition])
        
        assert validator("hello").ok is True
        assert validator(123).ok is False
        assert "Value must be of type str" in validator(123).errors
        
        # Custom message
        custom_condition = guard_type(int, "Must be an integer value")
        custom_validator = guard([custom_condition])
        result = custom_validator("not int")
        assert "Must be an integer value" in result.errors

    def test_guard_range(self):
        """Should create condition to check numeric ranges."""
        # Both min and max
        condition = guard_range(min_val=0, max_val=100)
        validator = guard([condition])
        
        assert validator(50).ok is True
        assert validator(-5).ok is False
        assert validator(150).ok is False
        
        # Min only
        min_condition = guard_range(min_val=18)
        min_validator = guard([min_condition])
        assert min_validator(25).ok is True
        assert min_validator(16).ok is False
        
        # Max only
        max_condition = guard_range(max_val=100)
        max_validator = guard([max_condition])
        assert max_validator(50).ok is True
        assert max_validator(150).ok is False

    def test_guard_length(self):
        """Should create condition to check length of values."""
        condition = guard_length(min_len=3, max_len=10)
        validator = guard([condition])
        
        assert validator("hello").ok is True
        assert validator("hi").ok is False  # too short
        assert validator("this is way too long").ok is False  # too long
        
        # Works with lists too
        assert validator([1, 2, 3, 4]).ok is True
        assert validator([1]).ok is False
        
        # Custom message
        custom_condition = guard_length(min_len=5, message="Password too short")
        custom_validator = guard([custom_condition])
        result = custom_validator("abc")
        assert "Password too short" in result.errors

    def test_convenience_functions_integration(self):
        """Should work together in realistic validation scenarios."""
        # User registration validation
        conditions = [
            guard_not_none("Username required"),
            guard_type(str, "Username must be string"),
            guard_length(min_len=3, max_len=20, message="Username must be 3-20 characters"),
            GuardCondition(lambda x: x.isalnum(), "Username must be alphanumeric")
        ]
        
        validator = guard(conditions)
        
        # Valid username
        assert validator("alice123").ok is True
        
        # Various failures
        assert validator(None).ok is False
        assert validator(123).ok is False
        assert validator("ab").ok is False  # too short
        assert validator("this_username_is_way_too_long").ok is False  # too long
        assert validator("alice@123").ok is False  # not alphanumeric


class TestProvedRules:
    """Spec S11 to S14: the rules proved in Lean (23 Nov 2026)."""

    def test_s11_a_check_that_throws_has_not_passed(self):
        g = guard([
            {"check": lambda x: len(x) > 0, "message": "must not be empty"},
            {"check": lambda x: x is not None, "message": "must not be null"},
        ])
        r = g(None)
        assert not r.ok and len(r.errors) == 2
        assert r.errors[0].startswith("must not be empty") and r.errors[1] == "must not be null"
        assert g("ok").ok

    def test_s12_every_condition_is_looked_at_once_in_order(self):
        calls = [0, 0, 0]

        def cond(i, passes):
            def check(x):
                calls[i] += 1
                return passes
            return {"check": check, "message": f"c{i}"}

        r = guard([cond(0, False), cond(1, False), cond(2, True)])(1)
        assert not r.ok and list(r.errors) == ["c0", "c1"] and calls == [1, 1, 1]

    def test_s13_a_plain_function_returning_a_coroutine_is_awaited(self):
        async def never_ok(x):
            return False

        r = asyncio.run(guard_async([{"check": lambda x: never_ok(x), "message": "always fails"}])(1))
        assert not r.ok and list(r.errors) == ["always fails"]

    def test_s14_two_guards_are_one_guard_with_all_the_conditions(self):
        a = [{"check": lambda x: x > 0, "message": "positive"}]
        b = [{"check": lambda x: x % 2 == 0, "message": "even"}]
        for x in (4, 3, -3):
            both, ra, rb = guard(a + b)(x), guard(a)(x), guard(b)(x)
            assert both.ok == (ra.ok and rb.ok)
            assert list(both.errors or ()) == list(ra.errors or ()) + list(rb.errors or ())


def test_a_length_at_the_limits_passes():
    # found by a mutation sweep (29 Nov 2026): no test looked at a length exactly at a limit
    v = guard([guard_length(min_len=3, max_len=5)])
    assert v("abc").ok and v("abcde").ok and not v("ab").ok and not v("abcdef").ok
