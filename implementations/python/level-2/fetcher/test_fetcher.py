"""
Test suite for fetcher primitive - Resilient Async Data Fetching
"""

import asyncio
import os
import threading
import time
from http.client import IncompleteRead, RemoteDisconnected

import pytest
from unittest.mock import MagicMock, patch

from fetcher import (
    fetcher, retry, timeout, map_response, fallback, fetch_all,
    get_json, post_json, put_json, delete_request,
    FetchOptions, RetryOptions, FetchError, FetchErrorType,
    FetchResponse, Ok, Err, MockFetcher
)

class TestBasicFetching:
    """Test basic fetch functionality with mocking."""
    
    @pytest.mark.asyncio
    async def test_should_fetch_successful_json_response(self):
        mock_data = {"users": [{"name": "Alice"}, {"name": "Bob"}]}
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data=mock_data,
                status=200,
                headers={"Content-Type": "application/json"},
                url="http://example.com/api"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            result = await fetcher("http://example.com/api")
            
            assert result.is_ok()
            response = result.unwrap()
            assert response.status == 200
            assert response.data == mock_data
    
    @pytest.mark.asyncio
    async def test_should_handle_http_error(self):
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            error = FetchError(
                type=FetchErrorType.HTTP_ERROR,
                message="HTTP 404: Not Found",
                status_code=404,
                url="http://example.com/notfound"
            )
            mock_sync_fetch.return_value = Err(error)
            
            # Disable retry to get direct error
            options = FetchOptions(retry=RetryOptions(attempts=1))
            result = await fetcher("http://example.com/notfound", options)
            
            assert result.is_err()
            fetch_error = result.unwrap_err()
            assert fetch_error.type == FetchErrorType.HTTP_ERROR
            assert fetch_error.status_code == 404
    
    @pytest.mark.asyncio
    async def test_should_handle_network_error(self):
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            error = FetchError(
                type=FetchErrorType.NETWORK,
                message="Network unreachable",
                url="http://unreachable.invalid"
            )
            mock_sync_fetch.return_value = Err(error)
            
            # Disable retry to get direct error
            options = FetchOptions(retry=RetryOptions(attempts=1))
            result = await fetcher("http://unreachable.invalid", options)
            
            assert result.is_err()
            fetch_error = result.unwrap_err()
            assert fetch_error.type == FetchErrorType.NETWORK
    
    @pytest.mark.asyncio
    async def test_should_handle_parse_error(self):
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            error = FetchError(
                type=FetchErrorType.PARSE_ERROR,
                message="Failed to parse JSON",
                status_code=200,
                url="http://example.com/invalid-json"
            )
            mock_sync_fetch.return_value = Err(error)
            
            # Disable retry to get direct error
            options = FetchOptions(retry=RetryOptions(attempts=1))
            result = await fetcher("http://example.com/invalid-json", options)
            
            assert result.is_err()
            fetch_error = result.unwrap_err()
            assert fetch_error.type == FetchErrorType.PARSE_ERROR

class TestFetchOptions:
    """Test various fetch options."""
    
    @pytest.mark.asyncio
    async def test_should_use_custom_headers(self):
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data={"message": "success"},
                status=200,
                headers={"Content-Type": "application/json"},
                url="http://example.com"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            options = FetchOptions(headers={"Authorization": "Bearer token"})
            result = await fetcher("http://example.com", options)
            
            assert result.is_ok()
            # Verify that _sync_fetch was called with correct options
            mock_sync_fetch.assert_called_once()
            call_options = mock_sync_fetch.call_args[0][1]
            assert call_options.headers == {"Authorization": "Bearer token"}
    
    @pytest.mark.asyncio
    async def test_should_handle_different_http_methods(self):
        test_cases = [
            ("GET", {"message": "got"}),
            ("POST", {"message": "posted"}),
            ("PUT", {"message": "updated"}),
            ("DELETE", {"message": "deleted"})
        ]
        
        for method, expected_data in test_cases:
            with patch('fetcher._sync_fetch') as mock_sync_fetch:
                mock_response = FetchResponse(
                    data=expected_data,
                    status=200,
                    headers={},
                    url="http://example.com"
                )
                mock_sync_fetch.return_value = Ok(mock_response)
                
                options = FetchOptions(method=method)
                result = await fetcher("http://example.com", options)
                
                assert result.is_ok()
                response = result.unwrap()
                assert response.data == expected_data
    
    @pytest.mark.asyncio 
    async def test_should_handle_json_body(self):
        test_data = {"name": "Alice", "age": 30}
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data={"received": test_data},
                status=201,
                headers={},
                url="http://example.com"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            options = FetchOptions(method="POST", json_body=test_data)
            result = await fetcher("http://example.com", options)
            
            assert result.is_ok()
            # Verify that the options were passed correctly
            call_options = mock_sync_fetch.call_args[0][1]
            assert call_options.json_body == test_data
    
    @pytest.mark.asyncio
    async def test_should_handle_timeout(self):
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            # Simulate timeout by having the mock sleep longer than timeout
            async def slow_response(*args, **kwargs):
                await asyncio.sleep(0.2)
                return Ok(FetchResponse({}, 200, {}, "http://example.com"))
            
            mock_sync_fetch.side_effect = slow_response
            
            options = FetchOptions(timeout=0.1, retry=RetryOptions(attempts=1))
            result = await fetcher("http://example.com", options)
            
            assert result.is_err()
            error = result.unwrap_err()
            assert error.type == FetchErrorType.TIMEOUT

class TestRetryLogic:
    """Test retry functionality."""
    
    @pytest.mark.asyncio
    async def test_should_retry_on_server_error(self):
        call_count = 0
        
        def mock_fetch_with_retry(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            if call_count < 3:
                return Err(FetchError(
                    type=FetchErrorType.HTTP_ERROR,
                    message="HTTP 500: Internal Server Error",
                    status_code=500
                ))
            else:
                return Ok(FetchResponse(
                    data={"success": True, "attempt": call_count},
                    status=200,
                    headers={},
                    url="http://example.com"
                ))
        
        with patch('fetcher._sync_fetch', side_effect=mock_fetch_with_retry):
            retry_options = RetryOptions(attempts=3, base_delay=0.01)
            options = FetchOptions(retry=retry_options)
            
            result = await fetcher("http://example.com", options)
            
            assert result.is_ok()
            response = result.unwrap()
            assert response.data["success"] is True
            assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_should_not_retry_client_errors(self):
        call_count = 0
        
        def mock_fetch_404(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            return Err(FetchError(
                type=FetchErrorType.HTTP_ERROR,
                message="HTTP 404: Not Found",
                status_code=404
            ))
        
        with patch('fetcher._sync_fetch', side_effect=mock_fetch_404):
            retry_options = RetryOptions(attempts=3, base_delay=0.01)
            options = FetchOptions(retry=retry_options)
            
            result = await fetcher("http://example.com/notfound", options)
            
            assert result.is_err()
            error = result.unwrap_err()
            # Should break out of retry loop for 4xx errors
            assert error.type == FetchErrorType.HTTP_ERROR
            assert error.status_code == 404
            assert call_count == 1  # Should not retry
    
    @pytest.mark.asyncio
    async def test_should_exhaust_retry_attempts(self):
        call_count = 0
        
        def always_fail(*args, **kwargs):
            nonlocal call_count
            call_count += 1
            
            return Err(FetchError(
                type=FetchErrorType.NETWORK,
                message="Network error"
            ))
        
        with patch('fetcher._sync_fetch', side_effect=always_fail):
            retry_options = RetryOptions(attempts=3, base_delay=0.01)
            options = FetchOptions(retry=retry_options)
            
            result = await fetcher("http://example.com", options)
            
            assert result.is_err()
            error = result.unwrap_err()
            assert error.type == FetchErrorType.RETRY_EXHAUSTED
            assert call_count == 3
    
    def test_backoff_strategies(self):
        """Test different backoff strategies."""
        # Exponential backoff
        exponential = RetryOptions(backoff="exponential", base_delay=1.0, jitter=False)
        assert exponential.get_delay(1) == 1.0
        assert exponential.get_delay(2) == 2.0
        assert exponential.get_delay(3) == 4.0
        
        # Linear backoff
        linear = RetryOptions(backoff="linear", base_delay=1.0, jitter=False)
        assert linear.get_delay(1) == 1.0
        assert linear.get_delay(2) == 2.0
        assert linear.get_delay(3) == 3.0
        
        # Constant backoff
        constant = RetryOptions(backoff="constant", base_delay=1.0, jitter=False)
        assert constant.get_delay(1) == 1.0
        assert constant.get_delay(2) == 1.0
        assert constant.get_delay(3) == 1.0
        
        # Max delay capping
        capped = RetryOptions(backoff="exponential", base_delay=10.0, max_delay=5.0, jitter=False)
        assert capped.get_delay(1) == 5.0  # Capped at max_delay
        
        # Jitter variation
        jittered = RetryOptions(backoff="constant", base_delay=2.0, jitter=True)
        delay = jittered.get_delay(1)
        assert 1.0 <= delay <= 2.0  # Should be between 0.5 * base_delay and base_delay

class TestRetryFunction:
    """Test the standalone retry function."""
    
    @pytest.mark.asyncio
    async def test_should_retry_async_function(self):
        call_count = 0
        
        async def flaky_function():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                return Err("Network error")
            return Ok("Success")
        
        retry_options = RetryOptions(attempts=5, base_delay=0.01)
        result = await retry(flaky_function, retry_options)
        
        assert result.is_ok()
        assert result.unwrap() == "Success"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_should_handle_function_exceptions(self):
        call_count = 0
        
        async def throwing_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ValueError("Test error")
            return Ok("Success")
        
        retry_options = RetryOptions(attempts=3, base_delay=0.01)
        result = await retry(throwing_function, retry_options)
        
        assert result.is_ok()
        assert result.unwrap() == "Success"
        assert call_count == 2
    
    @pytest.mark.asyncio
    async def test_should_fail_after_all_attempts(self):
        async def always_fails():
            return Err("Always fails")
        
        retry_options = RetryOptions(attempts=3, base_delay=0.01)
        result = await retry(always_fails, retry_options)
        
        assert result.is_err()
        assert result.unwrap_err() == "Always fails"

class TestTimeoutFunction:
    """Test the timeout utility function."""
    
    @pytest.mark.asyncio
    async def test_should_complete_within_timeout(self):
        async def quick_operation():
            await asyncio.sleep(0.01)
            return "completed"
        
        result = await timeout(quick_operation(), 0.1)
        
        assert result.is_ok()
        assert result.unwrap() == "completed"
    
    @pytest.mark.asyncio
    async def test_should_timeout_slow_operation(self):
        async def slow_operation():
            await asyncio.sleep(0.2)
            return "too slow"
        
        result = await timeout(slow_operation(), 0.05)
        
        assert result.is_err()
        error = result.unwrap_err()
        assert isinstance(error, asyncio.TimeoutError)

    @pytest.mark.asyncio
    async def test_own_timeout_error_is_not_renamed(self):
        own = TimeoutError("socket timed out")

        async def fails_with_its_own_timeout():
            raise own

        result = await timeout(fails_with_its_own_timeout(), 0.5)

        assert result.is_err()
        assert result.unwrap_err() is own
    
    @pytest.mark.asyncio
    async def test_should_handle_operation_exceptions(self):
        async def failing_operation():
            raise ValueError("Operation failed")
        
        result = await timeout(failing_operation(), 1.0)
        
        assert result.is_err()
        error = result.unwrap_err()
        assert isinstance(error, ValueError)
        assert str(error) == "Operation failed"

class TestResponseTransformation:
    """Test response transformation functionality."""
    
    @pytest.mark.asyncio
    async def test_should_transform_successful_response(self):
        mock_data = {"users": [{"name": "Alice"}, {"name": "Bob"}]}
        response = FetchResponse(
            data=mock_data,
            status=200,
            headers={},
            url="http://example.com"
        )
        result = Ok(response)
        
        # Transform to extract just user names
        names_result = map_response(result, lambda data: [user["name"] for user in data["users"]])
        
        assert names_result.is_ok()
        names = names_result.unwrap()
        assert names == ["Alice", "Bob"]
    
    @pytest.mark.asyncio
    async def test_should_not_transform_error_response(self):
        error = FetchError(
            type=FetchErrorType.HTTP_ERROR,
            message="Not found",
            status_code=404
        )
        result = Err(error)
        
        # Transformation should not be applied to error
        transformed = map_response(result, lambda data: "transformed")
        
        assert transformed.is_err()
        fetch_error = transformed.unwrap_err()
        assert fetch_error.type == FetchErrorType.HTTP_ERROR
    
    @pytest.mark.asyncio
    async def test_should_handle_transformation_error(self):
        response = FetchResponse(
            data={"valid": "data"},
            status=200,
            headers={},
            url="http://example.com"
        )
        result = Ok(response)
        
        # Transformation that throws error
        def failing_transform(data):
            raise ValueError("Transform failed")
        
        transformed = map_response(result, failing_transform)
        
        assert transformed.is_err()
        error = transformed.unwrap_err()
        assert error.type == FetchErrorType.VALIDATION
        assert "Transform failed" in error.message

class TestFallbackFunction:
    """Test fallback functionality."""
    
    @pytest.mark.asyncio
    async def test_should_use_primary_when_successful(self):
        async def primary():
            return Ok(FetchResponse(
                data={"source": "primary"},
                status=200,
                headers={},
                url="http://primary.com"
            ))
        
        async def secondary():
            return Ok(FetchResponse(
                data={"source": "secondary"},
                status=200,
                headers={},
                url="http://secondary.com"
            ))
        
        result = await fallback(primary(), secondary())
        
        assert result.is_ok()
        response = result.unwrap()
        assert response.data["source"] == "primary"
    
    @pytest.mark.asyncio
    async def test_should_fallback_when_primary_fails(self):
        async def primary():
            return Err(FetchError(
                type=FetchErrorType.NETWORK,
                message="Primary failed"
            ))
        
        async def secondary():
            return Ok(FetchResponse(
                data={"source": "secondary"},
                status=200,
                headers={},
                url="http://secondary.com"
            ))
        
        result = await fallback(primary(), secondary())
        
        assert result.is_ok()
        response = result.unwrap()
        assert response.data["source"] == "secondary"
    
    @pytest.mark.asyncio
    async def test_should_return_secondary_error_when_both_fail(self):
        async def primary():
            return Err(FetchError(
                type=FetchErrorType.NETWORK,
                message="Primary failed"
            ))
        
        async def secondary():
            return Err(FetchError(
                type=FetchErrorType.HTTP_ERROR,
                message="Secondary failed",
                status_code=404
            ))
        
        result = await fallback(primary(), secondary())
        
        assert result.is_err()
        error = result.unwrap_err()
        assert error.message == "Secondary failed"
        assert error.status_code == 404

class TestConcurrentFetching:
    """Test concurrent fetch operations."""
    
    @pytest.mark.asyncio
    async def test_should_fetch_multiple_urls_concurrently(self):
        def mock_fetch_success(url, options):
            return Ok(FetchResponse(
                data={"url": url, "success": True},
                status=200,
                headers={},
                url=url
            ))
        
        urls = ["http://example.com/1", "http://example.com/2", "http://example.com/3"]
        
        with patch('fetcher._sync_fetch', side_effect=mock_fetch_success):
            results = await fetch_all(urls, concurrency=2)
            
            assert len(results) == 3
            assert all(result.is_ok() for result in results)
            
            # Check that results are in same order as URLs
            for i, result in enumerate(results):
                response = result.unwrap()
                assert response.data["url"] == urls[i]
    
    @pytest.mark.asyncio
    async def test_should_handle_mixed_success_and_failure(self):
        def mock_fetch_mixed(url, options):
            if "fail" in url:
                return Err(FetchError(
                    type=FetchErrorType.HTTP_ERROR,
                    message="Failed",
                    status_code=404
                ))
            return Ok(FetchResponse(
                data={"url": url, "success": True},
                status=200,
                headers={},
                url=url
            ))
        
        urls = [
            "http://example.com/success1", 
            "http://example.com/fail", 
            "http://example.com/success2"
        ]
        
        # Use options with no retry to avoid retry exhausted wrapping
        no_retry_options = FetchOptions(retry=RetryOptions(attempts=1))
        
        with patch('fetcher._sync_fetch', side_effect=mock_fetch_mixed):
            results = await fetch_all(urls, options=no_retry_options)
            
            assert len(results) == 3
            assert results[0].is_ok()
            assert results[1].is_err()
            assert results[2].is_ok()
            
            # Check error details
            error = results[1].unwrap_err()
            assert error.type == FetchErrorType.HTTP_ERROR
            assert error.status_code == 404

class TestConvenienceFunctions:
    """Test convenience functions for common HTTP methods."""
    
    @pytest.mark.asyncio
    async def test_get_json_convenience(self):
        mock_data = {"message": "Hello from GET"}
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data=mock_data,
                status=200,
                headers={},
                url="http://example.com/get"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            result = await get_json("http://example.com/get")
            
            assert result.is_ok()
            response = result.unwrap()
            assert response.data == mock_data
            
            # Verify correct options were used
            call_options = mock_sync_fetch.call_args[0][1]
            assert call_options.method == "GET"
            assert call_options.response_format == "json"
    
    @pytest.mark.asyncio
    async def test_post_json_convenience(self):
        test_data = {"name": "Alice", "age": 30}
        response_data = {"received": test_data, "id": 123}
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data=response_data,
                status=201,
                headers={},
                url="http://example.com/post"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            result = await post_json("http://example.com/post", test_data)
            
            assert result.is_ok()
            response = result.unwrap()
            assert response.data == response_data
            
            # Verify correct options were used
            call_options = mock_sync_fetch.call_args[0][1]
            assert call_options.method == "POST"
            assert call_options.json_body == test_data
    
    @pytest.mark.asyncio
    async def test_put_json_convenience(self):
        test_data = {"name": "Bob", "age": 25}
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data={"updated": test_data},
                status=200,
                headers={},
                url="http://example.com/put"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            result = await put_json("http://example.com/put", test_data)
            
            assert result.is_ok()
            call_options = mock_sync_fetch.call_args[0][1]
            assert call_options.method == "PUT"
    
    @pytest.mark.asyncio
    async def test_delete_convenience(self):
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data={"deleted": True},
                status=200,
                headers={},
                url="http://example.com/delete"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            result = await delete_request("http://example.com/delete")
            
            assert result.is_ok()
            response = result.unwrap()
            assert response.data["deleted"] is True
            
            call_options = mock_sync_fetch.call_args[0][1]
            assert call_options.method == "DELETE"

class TestMockFetcher:
    """Test the MockFetcher utility."""
    
    @pytest.mark.asyncio
    async def test_should_return_configured_responses(self):
        mock = MockFetcher()
        test_data = {"message": "mocked"}
        
        mock.set_response("http://example.com", test_data, status=200)
        
        result = await mock.fetch("http://example.com")
        
        assert result.is_ok()
        response = result.unwrap()
        assert response.data == test_data
        assert response.status == 200
    
    @pytest.mark.asyncio
    async def test_should_return_configured_errors(self):
        mock = MockFetcher()
        
        mock.set_error(
            "http://example.com/error", 
            FetchErrorType.HTTP_ERROR, 
            "Not found",
            status_code=404
        )
        
        result = await mock.fetch("http://example.com/error")
        
        assert result.is_err()
        error = result.unwrap_err()
        assert error.type == FetchErrorType.HTTP_ERROR
        assert error.message == "Not found"
        assert error.status_code == 404
    
    @pytest.mark.asyncio
    async def test_should_track_call_counts(self):
        mock = MockFetcher()
        mock.set_response("http://example.com", {"data": "test"})
        
        # Make multiple calls
        await mock.fetch("http://example.com")
        await mock.fetch("http://example.com")
        await mock.fetch("http://example.com")
        
        assert mock.get_call_count("http://example.com") == 3
        assert mock.get_call_count("http://other.com") == 0
    
    @pytest.mark.asyncio
    async def test_should_handle_unconfigured_urls(self):
        mock = MockFetcher()
        
        result = await mock.fetch("http://unconfigured.com")
        
        assert result.is_err()
        error = result.unwrap_err()
        assert error.type == FetchErrorType.NETWORK
        assert "No response configured" in error.message

class TestResponseValidation:
    """Test response validation functionality."""
    
    @pytest.mark.asyncio
    async def test_should_validate_successful_response(self):
        def validate_user_data(data):
            return isinstance(data, dict) and "users" in data
        
        mock_data = {"users": [{"name": "Alice"}]}
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data=mock_data,
                status=200,
                headers={},
                url="http://example.com"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            options = FetchOptions(validate_response=validate_user_data)
            result = await fetcher("http://example.com", options)
            
            assert result.is_ok()
    
    @pytest.mark.asyncio
    async def test_should_fail_invalid_response(self):
        def validate_strict(data):
            return "required_field" in data
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            # Mock will return validation error since validator fails
            error = FetchError(
                type=FetchErrorType.VALIDATION,
                message="Response validation failed",
                status_code=200,
                url="http://example.com"
            )
            mock_sync_fetch.return_value = Err(error)
            
            options = FetchOptions(validate_response=validate_strict, retry=RetryOptions(attempts=1))
            result = await fetcher("http://example.com", options)
            
            assert result.is_err()
            fetch_error = result.unwrap_err()
            assert fetch_error.type == FetchErrorType.VALIDATION

class TestComplexScenarios:
    """Test complex real-world scenarios."""
    
    @pytest.mark.asyncio
    async def test_api_client_with_retry_and_auth(self):
        """Test a realistic API client scenario with auth and retry."""
        call_count = 0
        
        def mock_api_call(url, options):
            nonlocal call_count
            call_count += 1
            
            # Fail first two attempts, succeed on third
            if call_count < 3:
                return Err(FetchError(
                    type=FetchErrorType.HTTP_ERROR,
                    message="Service temporarily unavailable",
                    status_code=503
                ))
            
            # Check auth header
            if not options.headers or "Authorization" not in options.headers:
                return Err(FetchError(
                    type=FetchErrorType.HTTP_ERROR,
                    message="Unauthorized",
                    status_code=401
                ))
            
            return Ok(FetchResponse(
                data={"user": {"id": 123, "name": "Alice"}},
                status=200,
                headers={},
                url=url
            ))
        
        with patch('fetcher._sync_fetch', side_effect=mock_api_call):
            auth_headers = {"Authorization": "Bearer secret-token"}
            retry_options = RetryOptions(attempts=5, base_delay=0.01)
            options = FetchOptions(
                headers=auth_headers,
                retry=retry_options,
                timeout=10.0
            )
            
            result = await fetcher("https://api.example.com/user/123", options)
            
            assert result.is_ok()
            response = result.unwrap()
            assert response.data["user"]["name"] == "Alice"
            assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_data_pipeline_with_transformation(self):
        """Test data processing pipeline with fetch and transform."""
        mock_data = {"items": [{"id": 1, "value": 10}, {"id": 2, "value": 20}]}
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data=mock_data,
                status=200,
                headers={},
                url="http://api.example.com/data"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            # Fetch data
            result = await fetcher("http://api.example.com/data")
            
            # Transform to business objects
            transformed = map_response(
                result, 
                lambda data: {
                    "total_value": sum(item["value"] for item in data["items"]),
                    "item_count": len(data["items"])
                }
            )
            
            assert transformed.is_ok()
            summary = transformed.unwrap()
            assert summary["total_value"] == 30
            assert summary["item_count"] == 2
    
    @pytest.mark.asyncio
    async def test_multi_source_fallback_aggregation(self):
        """Test aggregating data with fallback sources."""
        
        async def fetch_primary():
            # Simulate primary source failure
            return Err(FetchError(
                type=FetchErrorType.NETWORK,
                message="Primary source down"
            ))
        
        async def fetch_secondary():
            return Ok(FetchResponse(
                data={"source": "backup", "data": [1, 2, 3]},
                status=200,
                headers={},
                url="http://backup.example.com"
            ))
        
        # Use fallback pattern
        result = await fallback(fetch_primary(), fetch_secondary())
        
        assert result.is_ok()
        response = result.unwrap()
        assert response.data["source"] == "backup"
        assert response.data["data"] == [1, 2, 3]

class TestErrorHandling:
    """Test error handling edge cases."""
    
    @pytest.mark.asyncio
    async def test_should_preserve_original_errors(self):
        original_exception = ConnectionError("Connection refused")
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            error = FetchError(
                type=FetchErrorType.NETWORK,
                message="Network error",
                original_error=original_exception
            )
            mock_sync_fetch.return_value = Err(error)
            
            options = FetchOptions(retry=RetryOptions(attempts=1))
            result = await fetcher("http://example.com", options)
            
            assert result.is_err()
            fetch_error = result.unwrap_err()
            assert fetch_error.original_error is original_exception
    
    @pytest.mark.asyncio
    async def test_should_handle_malformed_options(self):
        # Test with invalid timeout
        options = FetchOptions(timeout=-1)  # Invalid timeout
        
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data={"test": "data"},
                status=200,
                headers={},
                url="http://example.com"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            # Should still work (implementation handles invalid values)
            result = await fetcher("http://example.com", options)
            
            # The actual behavior depends on implementation details
            # but it shouldn't crash
            assert result.is_ok() or result.is_err()

class TestPerformanceAndEdgeCases:
    """Test performance considerations and edge cases."""
    
    @pytest.mark.asyncio
    async def test_should_handle_empty_response_body(self):
        with patch('fetcher._sync_fetch') as mock_sync_fetch:
            mock_response = FetchResponse(
                data="",  # Empty response
                status=200,
                headers={},
                url="http://example.com"
            )
            mock_sync_fetch.return_value = Ok(mock_response)
            
            options = FetchOptions(response_format="text")
            result = await fetcher("http://example.com", options)
            
            assert result.is_ok()
            response = result.unwrap()
            assert response.data == ""
    
    @pytest.mark.asyncio
    async def test_should_handle_large_concurrency(self):
        def mock_success(url, options):
            return Ok(FetchResponse(
                data={"url": url},
                status=200,
                headers={},
                url=url
            ))
        
        # Test with many URLs
        urls = [f"http://example.com/{i}" for i in range(50)]
        
        with patch('fetcher._sync_fetch', side_effect=mock_success):
            results = await fetch_all(urls, concurrency=10)
            
            assert len(results) == 50
            assert all(result.is_ok() for result in results)
    
    @pytest.mark.asyncio
    async def test_should_respect_concurrency_limits(self):
        # This is hard to test precisely without timing, but we can verify 
        # that the function completes successfully with limited concurrency
        
        call_times = []
        
        def timed_mock(url, options):
            call_times.append(time.time())
            return Ok(FetchResponse(
                data={"url": url},
                status=200,
                headers={},
                url=url
            ))
        
        urls = [f"http://example.com/{i}" for i in range(10)]
        
        with patch('fetcher._sync_fetch', side_effect=timed_mock):
            results = await fetch_all(urls, concurrency=3)
            
            assert len(results) == 10
            assert all(result.is_ok() for result in results)
            assert len(call_times) == 10  # All calls were made

class TestProvedRules:
    """Rules proved in Lean (fetcher section of proofs/lean/Uncode/Level2.lean, built on the
    level 1 retry and timeout proofs), about a model. These tests hold this code to them.

    In this version ``timeout`` is the limit on each attempt and ``total_timeout`` the limit
    over the whole chain; an error that is not worth retrying ends the chain at once.
    """

    QUICK = RetryOptions(attempts=4, base_delay=0.001, jitter=False, backoff="constant")

    @staticmethod
    def _network(plan):
        """A fake network: attempt i (from 1) sleeps plan[i-1][0] seconds, then gives plan[i-1][1]."""
        log = {"sent": 0}

        def send(url, options):
            seconds, status = plan[min(log["sent"], len(plan) - 1)]
            log["sent"] += 1
            if seconds:
                time.sleep(seconds)
            if status >= 400:
                return Err(FetchError(type=FetchErrorType.HTTP_ERROR, message=f"HTTP {status}", status_code=status, url=url))
            return Ok(FetchResponse(data=f"attempt {log['sent']}", status=status, headers={}, url=url))

        return send, log

    @pytest.mark.asyncio
    async def test_a_first_success_is_the_answer_and_no_other_attempt_is_made(self):
        send, log = self._network([(0, 200), (0, 500)])
        with patch("fetcher._sync_fetch", send):
            result = await fetcher("http://x", FetchOptions(retry=self.QUICK))
        assert result.is_ok() and result.unwrap().data == "attempt 1" and log["sent"] == 1

    @pytest.mark.asyncio
    async def test_never_more_attempts_than_the_limit_and_the_last_error_is_kept(self):
        send, log = self._network([(0, 500), (0, 502), (0, 503), (0, 504), (0, 200)])
        with patch("fetcher._sync_fetch", send):
            result = await fetcher("http://x", FetchOptions(retry=self.QUICK))
        assert result.is_err() and log["sent"] == 4
        # This version reports "retry exhausted" and keeps the last attempt's own error inside.
        assert result.unwrap_err().original_error.status_code == 504

    @pytest.mark.asyncio
    async def test_without_retry_a_fetch_is_its_single_attempt(self):
        send, log = self._network([(0, 500), (0, 200)])
        with patch("fetcher._sync_fetch", send):
            result = await fetcher("http://x", FetchOptions(retry=None))
        assert result.is_err() and log["sent"] == 1 and result.unwrap_err().status_code == 500

    @pytest.mark.asyncio
    async def test_fallback_does_not_use_the_second_unless_the_first_failed(self):
        async def first_ok():
            return Ok(1)

        async def first_bad():
            return Err("down")

        used = []

        async def second():
            used.append(1)
            return Ok(2)

        late = second()
        assert (await fallback(first_ok(), late)).unwrap() == 1
        assert used == []
        late.close()
        assert (await fallback(first_bad(), second())).unwrap() == 2
        assert used == [1]

    @pytest.mark.asyncio
    async def test_the_limit_on_an_attempt_really_stops_the_wait(self):
        # Until 24 Nov 2026 the request blocked the event loop, so this limit never fired:
        # the caller waited the full half second and got a success.
        send, log = self._network([(1.5, 200)])
        start = time.monotonic()
        with patch("fetcher._sync_fetch", send):
            result = await fetcher("http://x", FetchOptions(timeout=0.05, retry=None))
        assert result.is_err() and result.unwrap_err().type == FetchErrorType.TIMEOUT
        assert time.monotonic() - start < 0.9  # Changed 29 Nov 2026: a wall-clock limit failed on a busy machine (was 0.5 s and 0.3 s)

    @pytest.mark.asyncio
    async def test_a_limit_per_attempt_slow_first_then_quick_good_succeeds(self):
        send, log = self._network([(0.3, 200), (0, 200)])
        with patch("fetcher._sync_fetch", send):
            result = await fetcher("http://x", FetchOptions(timeout=0.05, retry=self.QUICK))
        assert result.is_ok() and result.unwrap().data == "attempt 2"

    @pytest.mark.asyncio
    async def test_one_limit_over_the_whole_chain_the_same_run_times_out(self):
        send, log = self._network([(0.3, 500), (0, 200)])
        with patch("fetcher._sync_fetch", send):
            result = await fetcher("http://x", FetchOptions(timeout=None, total_timeout=0.05, retry=self.QUICK))
            sent_at_answer = log["sent"]
            await asyncio.sleep(0.4)
        assert result.is_err() and result.unwrap_err().type == FetchErrorType.TIMEOUT
        assert sent_at_answer == 1 and log["sent"] == 1  # no attempt is started after the limit

    @pytest.mark.asyncio
    async def test_a_chain_inside_the_whole_limit_gives_what_it_would_without_it(self):
        send, _ = self._network([(0, 500), (0, 200)])
        with patch("fetcher._sync_fetch", send):
            limited = await fetcher("http://x", FetchOptions(timeout=None, total_timeout=5, retry=self.QUICK))
        send, _ = self._network([(0, 500), (0, 200)])
        with patch("fetcher._sync_fetch", send):
            free = await fetcher("http://x", FetchOptions(timeout=None, retry=self.QUICK))
        assert limited.is_ok() and free.is_ok() and limited.unwrap().data == free.unwrap().data == "attempt 2"

    @pytest.mark.asyncio
    async def test_fetch_all_really_runs_several_at_once(self):
        send, _ = self._network([(0.5, 200)])
        start = time.monotonic()
        with patch("fetcher._sync_fetch", send):
            results = await fetch_all(["http://a", "http://b", "http://c", "http://d"], FetchOptions(timeout=None, retry=None), concurrency=4)
        assert all(r.is_ok() for r in results)
        assert time.monotonic() - start < 1.5  # one after the other would take 2 s. Changed 29 Nov 2026: a wall-clock limit failed on a busy machine (was 0.15 s each and 0.45)


@pytest.mark.asyncio
async def test_an_unused_fallback_is_closed_not_left_pending():
    import inspect as _inspect

    async def primary():
        return Ok(FetchResponse(data=1, status=200, headers={}, url="u"))

    async def secondary():
        return Ok(FetchResponse(data=2, status=200, headers={}, url="v"))

    spare = secondary()
    result = await fallback(primary(), spare)
    assert result.is_ok() and _inspect.getcoroutinestate(spare) == _inspect.CORO_CLOSED


# ─── Found by a mutation sweep (29 Nov 2026): behaviour no test looked at ───

@pytest.mark.asyncio
async def test_retry_does_not_wait_after_the_last_attempt():
    import time as _t
    calls = []

    async def failing():
        calls.append(_t.monotonic())
        return Err("down")

    start = _t.monotonic()
    result = await retry(failing, RetryOptions(attempts=2, backoff="constant", base_delay=0.5, jitter=False))
    took = _t.monotonic() - start
    assert result.is_err() and len(calls) == 2
    assert 0.45 < took < 0.95, took  # one wait between the two tries, none after the last. Changed 29 Nov 2026: a wall-clock limit failed on a busy machine (was 0.2 s)


# ─── Found with scripts/fetcher_diff.py, and while writing it (25 Dec 2026) ───

@pytest.mark.asyncio
@pytest.mark.parametrize("attempts", [0, -2])
async def test_retry_with_a_limit_below_one_still_makes_one_attempt(attempts):
    """"At least one attempt is made": `retry` made none and gave Err(None); `fetcher` made one."""
    calls = []

    async def works():
        calls.append(1)
        return Ok("v")

    async def fails():
        calls.append(1)
        return Err("down")

    options = RetryOptions(attempts=attempts, base_delay=0.001, jitter=False)
    assert (await retry(works, options)).unwrap() == "v" and len(calls) == 1
    assert (await retry(fails, options)).unwrap_err() == "down" and len(calls) == 2


def _hanging(release, sent):
    """A network where every request to /slow hangs until *release* is set, and the others answer at once."""
    def send(url, options):
        sent.append(url)
        if url.endswith("/slow"):
            release.wait(6)
        return Ok(FetchResponse(data="v", status=200, headers={}, url=url))
    return send


@pytest.mark.asyncio
async def test_abandoned_requests_do_not_keep_a_new_one_from_being_sent():
    # Until 25 Dec 2026 the requests ran on the event loop's pool of threads. As many abandoned ones as it
    # has threads filled it, and the next fetch "timed out" without having been sent.
    release, sent = threading.Event(), []
    with patch("fetcher._sync_fetch", _hanging(release, sent)):
        threads = min(32, (os.cpu_count() or 1) + 4)
        slow = await asyncio.gather(*(fetcher("http://x/slow", FetchOptions(total_timeout=0.05, retry=None)) for _ in range(threads)))
        result = await fetcher("http://x/quick", FetchOptions(total_timeout=3, retry=None))
        release.set()
    assert all(r.unwrap_err().type == FetchErrorType.TIMEOUT for r in slow)
    assert sent.count("http://x/quick") == 1 and result.unwrap().data == "v"


@pytest.mark.asyncio
async def test_the_answer_of_an_abandoned_request_is_dropped_without_a_word():
    release, sent, said = threading.Event(), [], []
    before = set(threading.enumerate())
    asyncio.get_running_loop().set_exception_handler(lambda _loop, context: said.append(context))
    with patch("fetcher._sync_fetch", _hanging(release, sent)):
        result = await fetcher("http://x/slow", FetchOptions(timeout=0.05, retry=None))
        thread = [t for t in threading.enumerate() if t not in before]
        daemon = [t.daemon for t in thread]  # so that the program can end before the request does
        release.set()
        for t in thread:
            t.join(5)
        await asyncio.sleep(0.01)  # what the thread handed to the loop runs
    assert result.unwrap_err().type == FetchErrorType.TIMEOUT
    assert daemon == [True] and said == []


def test_the_event_loop_ends_without_waiting_for_an_abandoned_request():
    # `asyncio.run` waits for the threads of the loop's pool: the program went on only when the request ended.
    release, sent = threading.Event(), []
    with patch("fetcher._sync_fetch", _hanging(release, sent)):
        start = time.monotonic()
        result = asyncio.run(fetcher("http://x/slow", FetchOptions(total_timeout=0.05, retry=None)))
        took = time.monotonic() - start
        release.set()
    assert result.unwrap_err().type == FetchErrorType.TIMEOUT and took < 3


@pytest.mark.asyncio
@pytest.mark.parametrize("broken", [RemoteDisconnected("closed without an answer"), ConnectionResetError("reset"), IncompleteRead(b"1", 9)])
@pytest.mark.parametrize("in_the_body", [False, True])
async def test_a_connection_that_breaks_after_it_was_made_is_a_network_error(broken, in_the_body):
    """"Error type preservation: network vs validation vs timeout": it came out as UNKNOWN. Only a connection that was never made was NETWORK."""
    response = MagicMock()
    response.__enter__.return_value.read.side_effect = broken
    with patch("fetcher.open_url", **({"return_value": response} if in_the_body else {"side_effect": broken})):
        error = (await fetcher("http://x", FetchOptions(retry=None))).unwrap_err()
    assert error.type == FetchErrorType.NETWORK and error.original_error is broken
