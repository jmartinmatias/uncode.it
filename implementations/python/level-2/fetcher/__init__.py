"""
fetcher — Resilient Async Data Fetching

Provides HTTP/data fetching with built-in retry, timeout, and error handling,
eliminating the need for explicit try/catch patterns.

Note: This implementation uses stdlib only for maximum compatibility.
In production, you might prefer ``aiohttp`` or ``httpx``.

Blocking I/O warning:
    The underlying ``_sync_fetch`` uses ``urllib.request.urlopen``, which
    performs **blocking** socket I/O.  When called from an ``async`` context
    (via ``fetcher()``), the blocking call runs on the event-loop thread,
    which **will stall** the loop for the duration of the HTTP request.
    For production async usage, replace ``_sync_fetch`` with an ``aiohttp``
    or ``httpx`` backend.
"""

from typing import (
    Callable, TypeVar, Generic, Union, Optional, List, Dict, Any,
    Awaitable, Tuple, Literal
)
from dataclasses import dataclass, field
import asyncio
import time
import json
import random
import inspect
import sys
import os
import importlib.util
from enum import Enum
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
import socket

T = TypeVar('T')
E = TypeVar('E')

# Import base Result types from L2 result, extending with method interface
def _load_l2_result():
    _root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
    _result_path = os.path.join(_root, 'implementations', 'python', 'level-2', 'result', '__init__.py')
    mod_name = 'result_l2_for_fetcher'
    if mod_name in sys.modules:
        return sys.modules[mod_name]
    spec = importlib.util.spec_from_file_location(mod_name, _result_path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[mod_name] = mod
    spec.loader.exec_module(mod)
    return mod

_result_mod = _load_l2_result()
_BaseOk = _result_mod.Ok
_BaseErr = _result_mod.Err
Result = _result_mod.Result

# Extend L2 Ok/Err with method-based interface for fetcher compatibility
@dataclass(frozen=True)
class Ok(_BaseOk):
    """Success result with method interface."""
    def is_ok(self) -> bool:
        return True
    def is_err(self) -> bool:
        return False
    def unwrap(self):
        return self.value
    def unwrap_err(self):
        raise ValueError("Called unwrap_err on Ok result")

@dataclass(frozen=True)
class Err(_BaseErr):
    """Error result with method interface."""
    def is_ok(self) -> bool:
        return False
    def is_err(self) -> bool:
        return True
    def unwrap(self):
        raise ValueError(f"Called unwrap on Err result: {self.error}")
    def unwrap_err(self):
        return self.error

class FetchErrorType(Enum):
    """Types of fetch errors."""
    NETWORK = "network"
    TIMEOUT = "timeout"
    HTTP_ERROR = "http_error"
    VALIDATION = "validation"
    RETRY_EXHAUSTED = "retry_exhausted"
    PARSE_ERROR = "parse_error"
    UNKNOWN = "unknown"

@dataclass(frozen=True)
class FetchError:
    """Detailed fetch error information."""
    type: FetchErrorType
    message: str
    status_code: Optional[int] = None
    url: Optional[str] = None
    attempt: Optional[int] = None
    original_error: Optional[Exception] = None

BackoffStrategy = Literal["exponential", "linear", "constant"]

@dataclass
class RetryOptions:
    """Configuration for retry behavior."""
    attempts: int = 3
    backoff: BackoffStrategy = "exponential"
    base_delay: float = 1.0
    max_delay: float = 60.0
    jitter: bool = True
    
    def get_delay(self, attempt: int) -> float:
        """Calculate delay for given attempt number."""
        if self.backoff == "exponential":
            delay = self.base_delay * (2 ** (attempt - 1))
        elif self.backoff == "linear":
            delay = self.base_delay * attempt
        else:  # constant
            delay = self.base_delay
        
        # Cap at max_delay
        delay = min(delay, self.max_delay)
        
        # Add jitter to prevent thundering herd
        if self.jitter:
            delay *= (0.5 + random.random() * 0.5)
        
        return delay

@dataclass
class FetchOptions:
    """Options for fetch operations."""
    timeout: Optional[float] = 30.0
    headers: Optional[Dict[str, str]] = None
    method: str = "GET"
    body: Optional[Union[str, bytes, Dict[str, Any]]] = None
    json_body: Optional[Dict[str, Any]] = None
    retry: Optional[RetryOptions] = field(default_factory=lambda: RetryOptions())
    follow_redirects: bool = True
    validate_response: Optional[Callable[[Dict[str, Any]], bool]] = None
    response_format: Literal["json", "text", "bytes"] = "json"

@dataclass
class FetchResponse:
    """Response data from fetch operation."""
    data: Any
    status: int
    headers: Dict[str, str]
    url: str

FetchResult = Result[FetchResponse, FetchError]
AsyncFetchResult = Awaitable[FetchResult]

def _parse_headers(headers_dict: Dict[str, str]) -> Dict[str, str]:
    """Parse headers from dict format."""
    return headers_dict or {}

def _prepare_request_data(options: FetchOptions) -> Tuple[Optional[bytes], Dict[str, str]]:
    """Prepare request data and headers."""
    headers = _parse_headers(options.headers)
    data = None
    
    if options.json_body:
        data = json.dumps(options.json_body).encode('utf-8')
        headers['Content-Type'] = 'application/json'
    elif options.body:
        if isinstance(options.body, dict):
            data = json.dumps(options.body).encode('utf-8')
            headers['Content-Type'] = 'application/json'
        elif isinstance(options.body, str):
            data = options.body.encode('utf-8')
        else:
            data = options.body
    
    return data, headers

async def fetcher(url: str, options: Optional[FetchOptions] = None) -> FetchResult:
    """
    Fetch data with built-in resilience (retry, timeout, error handling).
    
    Args:
        url: URL to fetch from
        options: Fetch configuration options
        
    Returns:
        Result containing response data or error
        
    Example:
        >>> result = await fetcher('https://api.github.com/users/octocat')
        >>> if result.is_ok():
        ...     user_data = result.unwrap()
    """
    if options is None:
        options = FetchOptions()
    
    async def single_fetch_attempt() -> FetchResult:
        """Single fetch attempt without retry."""
        try:
            # Call _sync_fetch; if it returns a coroutine (e.g. async mock),
            # await it directly so that timeout cancellation works properly.
            # Otherwise, for a real sync result, return it immediately.
            response = _sync_fetch(url, options)
            if inspect.isawaitable(response):
                response = await response
            return response
            
        except asyncio.TimeoutError:
            return Err(FetchError(
                type=FetchErrorType.TIMEOUT,
                message=f"Request timed out after {options.timeout}s",
                url=url
            ))
        except Exception as e:
            error_type = FetchErrorType.UNKNOWN
            if isinstance(e, (socket.error, URLError)):
                error_type = FetchErrorType.NETWORK
            elif isinstance(e, HTTPError):
                error_type = FetchErrorType.HTTP_ERROR
            
            return Err(FetchError(
                type=error_type,
                message=str(e),
                url=url,
                original_error=e
            ))
    
    # If no retry configured, just do single attempt
    if not options.retry or options.retry.attempts <= 1:
        if options.timeout:
            try:
                return await asyncio.wait_for(single_fetch_attempt(), timeout=options.timeout)
            except asyncio.TimeoutError:
                return Err(FetchError(
                    type=FetchErrorType.TIMEOUT,
                    message=f"Request timed out after {options.timeout}s",
                    url=url
                ))
        else:
            return await single_fetch_attempt()
    
    # Retry logic
    last_error = None
    non_retryable = False

    for attempt in range(1, options.retry.attempts + 1):
        if options.timeout:
            try:
                result = await asyncio.wait_for(single_fetch_attempt(), timeout=options.timeout)
            except asyncio.TimeoutError:
                result = Err(FetchError(
                    type=FetchErrorType.TIMEOUT,
                    message=f"Request timed out after {options.timeout}s",
                    url=url,
                    attempt=attempt
                ))
        else:
            result = await single_fetch_attempt()

        if result.is_ok():
            return result

        # Store error for potential return
        last_error = result.unwrap_err()

        # Don't retry on certain error types
        if last_error.type in [FetchErrorType.HTTP_ERROR, FetchErrorType.VALIDATION]:
            # Don't retry client errors (4xx) or validation errors
            if last_error.status_code and 400 <= last_error.status_code < 500:
                non_retryable = True
                break

        # If this was the last attempt, don't wait
        if attempt == options.retry.attempts:
            break

        # Wait before next attempt
        delay = options.retry.get_delay(attempt)
        await asyncio.sleep(delay)

    # Return original error directly for non-retryable errors
    if non_retryable:
        return Err(last_error)

    # All retries exhausted
    return Err(FetchError(
        type=FetchErrorType.RETRY_EXHAUSTED,
        message=f"All {options.retry.attempts} attempts failed. Last error: {last_error.message}",
        url=url,
        attempt=options.retry.attempts,
        original_error=last_error
    ))

def _sync_fetch(url: str, options: FetchOptions) -> FetchResult:
    """Synchronous fetch operation using urllib."""
    try:
        data, headers = _prepare_request_data(options)
        
        # Create request
        req = Request(url, data=data, headers=headers)
        req.get_method = lambda: options.method
        
        # Make request
        with urlopen(req, timeout=options.timeout) as response:
            response_data = response.read()
            response_headers = dict(response.headers)
            status_code = response.getcode()
            
            # Parse response based on requested format
            try:
                if options.response_format == "json":
                    parsed_data = json.loads(response_data.decode('utf-8'))
                elif options.response_format == "text":
                    parsed_data = response_data.decode('utf-8')
                else:  # bytes
                    parsed_data = response_data
            except (json.JSONDecodeError, UnicodeDecodeError) as e:
                return Err(FetchError(
                    type=FetchErrorType.PARSE_ERROR,
                    message=f"Failed to parse response as {options.response_format}: {str(e)}",
                    status_code=status_code,
                    url=url,
                    original_error=e
                ))
            
            # Validate response if validator provided
            if options.validate_response and options.response_format == "json":
                try:
                    if not options.validate_response(parsed_data):
                        return Err(FetchError(
                            type=FetchErrorType.VALIDATION,
                            message="Response validation failed",
                            status_code=status_code,
                            url=url
                        ))
                except Exception as e:
                    return Err(FetchError(
                        type=FetchErrorType.VALIDATION,
                        message=f"Response validation error: {str(e)}",
                        status_code=status_code,
                        url=url,
                        original_error=e
                    ))
            
            # Return successful response
            response_obj = FetchResponse(
                data=parsed_data,
                status=status_code,
                headers=response_headers,
                url=url
            )
            
            return Ok(response_obj)
            
    except HTTPError as e:
        return Err(FetchError(
            type=FetchErrorType.HTTP_ERROR,
            message=f"HTTP {e.code}: {e.reason}",
            status_code=e.code,
            url=url,
            original_error=e
        ))
    except URLError as e:
        return Err(FetchError(
            type=FetchErrorType.NETWORK,
            message=f"Network error: {e.reason}",
            url=url,
            original_error=e
        ))
    except Exception as e:
        return Err(FetchError(
            type=FetchErrorType.UNKNOWN,
            message=f"Unexpected error: {str(e)}",
            url=url,
            original_error=e
        ))

async def retry(
    async_fn: Callable[[], Awaitable[Result[T, E]]], 
    options: Optional[RetryOptions] = None
) -> Result[T, E]:
    """
    Retry an async function with configurable backoff strategy.
    
    Args:
        async_fn: Async function that returns a Result
        options: Retry configuration
        
    Returns:
        Result from successful attempt or final error
        
    Example:
        >>> async def fetch_user():
        ...     return await fetcher('/api/user/123')
        >>> result = await retry(fetch_user, RetryOptions(attempts=5))
    """
    if options is None:
        options = RetryOptions()
    
    last_error = None
    
    for attempt in range(1, options.attempts + 1):
        try:
            result = await async_fn()
            
            if result.is_ok():
                return result
            
            last_error = result.unwrap_err()
            
            # If this was the last attempt, don't wait
            if attempt == options.attempts:
                break
            
            # Wait before next attempt
            delay = options.get_delay(attempt)
            await asyncio.sleep(delay)
            
        except Exception as e:
            last_error = e
            
            if attempt == options.attempts:
                break
            
            delay = options.get_delay(attempt)
            await asyncio.sleep(delay)
    
    # Return the last error wrapped in Err
    if isinstance(last_error, Exception):
        return Err(last_error)
    else:
        return Err(last_error)

async def timeout(awaitable: Awaitable[T], timeout_seconds: float) -> Result[T, Exception]:
    """
    Add timeout to any awaitable operation.
    
    Args:
        awaitable: Async operation to timeout
        timeout_seconds: Timeout in seconds
        
    Returns:
        Result containing the value or timeout error
        
    Example:
        >>> result = await timeout(some_slow_operation(), 5.0)
    """
    try:
        result = await asyncio.wait_for(awaitable, timeout=timeout_seconds)
        return Ok(result)
    except asyncio.TimeoutError:
        return Err(asyncio.TimeoutError(f"Operation timed out after {timeout_seconds}s"))
    except Exception as e:
        return Err(e)

def map_response(result: Result[FetchResponse, FetchError], 
                transform_fn: Callable[[Any], T]) -> Result[T, FetchError]:
    """
    Transform response data if fetch was successful.
    
    Args:
        result: Result from fetch operation
        transform_fn: Function to transform the response data
        
    Returns:
        Result with transformed data or original error
        
    Example:
        >>> result = await fetcher('/api/user')
        >>> user = map_response(result, lambda data: User(data['name'], data['email']))
    """
    if result.is_ok():
        response = result.unwrap()
        try:
            transformed = transform_fn(response.data)
            return Ok(transformed)
        except Exception as e:
            return Err(FetchError(
                type=FetchErrorType.VALIDATION,
                message=f"Response transformation failed: {str(e)}",
                status_code=getattr(response, 'status', None),
                url=getattr(response, 'url', None),
                original_error=e
            ))
    else:
        return Err(result.unwrap_err())

async def fallback(
    primary: Awaitable[Result[T, E]], 
    secondary: Awaitable[Result[T, E]]
) -> Result[T, E]:
    """
    Try primary operation, fallback to secondary if it fails.
    
    Args:
        primary: Primary async operation
        secondary: Fallback async operation
        
    Returns:
        Result from primary if successful, otherwise from secondary
        
    Example:
        >>> result = await fallback(
        ...     fetcher('https://api1.example.com/data'),
        ...     fetcher('https://api2.example.com/data')
        ... )
    """
    primary_result = await primary
    
    if primary_result.is_ok():
        return primary_result
    
    # Primary failed, try secondary
    return await secondary

async def fetch_all(
    urls: List[str], 
    options: Optional[FetchOptions] = None,
    concurrency: int = 5
) -> List[Result[FetchResponse, FetchError]]:
    """
    Fetch multiple URLs concurrently with concurrency limit.
    
    Args:
        urls: List of URLs to fetch
        options: Fetch options to apply to all requests
        concurrency: Maximum number of concurrent requests
        
    Returns:
        List of results in same order as input URLs
        
    Example:
        >>> results = await fetch_all(['https://api.com/1', 'https://api.com/2'])
    """
    semaphore = asyncio.Semaphore(concurrency)
    
    async def bounded_fetch(url: str, index: int) -> Tuple[int, Result[FetchResponse, FetchError]]:
        async with semaphore:
            result = await fetcher(url, options)
            return index, result
    
    # Create all tasks
    tasks = [
        bounded_fetch(url, i) 
        for i, url in enumerate(urls)
    ]
    
    # Execute all tasks
    indexed_results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # Sort results by original index and extract values
    results = [None] * len(urls)
    for indexed_result in indexed_results:
        if isinstance(indexed_result, Exception):
            # Handle task execution exception
            error_result = Err(FetchError(
                type=FetchErrorType.UNKNOWN,
                message=f"Task execution failed: {str(indexed_result)}",
                original_error=indexed_result
            ))
            # Put error at first None position (fallback)
            for i, r in enumerate(results):
                if r is None:
                    results[i] = error_result
                    break
        else:
            index, result = indexed_result
            results[index] = result
    
    return results

# Utility functions for common fetch patterns
async def get_json(url: str, headers: Optional[Dict[str, str]] = None, 
                  timeout: Optional[float] = 30.0) -> FetchResult:
    """Convenience function for JSON GET requests."""
    options = FetchOptions(
        method="GET", 
        headers=headers, 
        response_format="json",
        timeout=timeout
    )
    return await fetcher(url, options)

async def post_json(url: str, data: Dict[str, Any], 
                   headers: Optional[Dict[str, str]] = None,
                   timeout: Optional[float] = 30.0) -> FetchResult:
    """Convenience function for JSON POST requests."""
    options = FetchOptions(
        method="POST", 
        json_body=data, 
        headers=headers, 
        response_format="json",
        timeout=timeout
    )
    return await fetcher(url, options)

async def put_json(url: str, data: Dict[str, Any], 
                  headers: Optional[Dict[str, str]] = None,
                  timeout: Optional[float] = 30.0) -> FetchResult:
    """Convenience function for JSON PUT requests."""
    options = FetchOptions(
        method="PUT", 
        json_body=data, 
        headers=headers, 
        response_format="json",
        timeout=timeout
    )
    return await fetcher(url, options)

async def delete_request(url: str, headers: Optional[Dict[str, str]] = None,
                        timeout: Optional[float] = 30.0) -> FetchResult:
    """Convenience function for DELETE requests."""
    options = FetchOptions(
        method="DELETE", 
        headers=headers, 
        response_format="json",
        timeout=timeout
    )
    return await fetcher(url, options)

# Mock fetcher for testing scenarios
class MockFetcher:
    """Mock fetcher for testing and development."""
    
    def __init__(self):
        self.responses = {}
        self.call_count = {}
        
    def set_response(self, url: str, response_data: Any, status: int = 200, 
                    headers: Optional[Dict[str, str]] = None):
        """Set mock response for a URL."""
        self.responses[url] = {
            'data': response_data,
            'status': status,
            'headers': headers or {}
        }
    
    def set_error(self, url: str, error_type: FetchErrorType, message: str, 
                 status_code: Optional[int] = None):
        """Set mock error for a URL."""
        self.responses[url] = FetchError(
            type=error_type,
            message=message,
            status_code=status_code,
            url=url
        )
    
    async def fetch(self, url: str, options: Optional[FetchOptions] = None) -> FetchResult:
        """Mock fetch operation."""
        self.call_count[url] = self.call_count.get(url, 0) + 1
        
        if url not in self.responses:
            return Err(FetchError(
                type=FetchErrorType.NETWORK,
                message=f"Mock: No response configured for {url}",
                url=url
            ))
        
        response = self.responses[url]
        
        if isinstance(response, FetchError):
            return Err(response)
        
        # Simulate potential async delay
        await asyncio.sleep(0.001)
        
        fetch_response = FetchResponse(
            data=response['data'],
            status=response['status'],
            headers=response['headers'],
            url=url
        )
        
        return Ok(fetch_response)
    
    def get_call_count(self, url: str) -> int:
        """Get number of calls made to a URL."""
        return self.call_count.get(url, 0)

__all__ = [
    'Result', 'Ok', 'Err',
    'FetchError', 'FetchErrorType', 'FetchResponse', 'FetchOptions', 'RetryOptions',
    'fetcher', 'retry', 'timeout', 'map_response', 'fallback', 'fetch_all',
    'get_json', 'post_json', 'put_json', 'delete_request',
    'MockFetcher'
]