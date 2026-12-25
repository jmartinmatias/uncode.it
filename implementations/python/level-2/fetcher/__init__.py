"""
fetcher — Resilient Async Data Fetching

Provides HTTP/data fetching with built-in retry, timeout, and error handling,
eliminating the need for explicit try/catch patterns.

Note:
    This implementation uses stdlib only for maximum compatibility.
    In production, prefer ``aiohttp`` or ``httpx`` for true non-blocking I/O.

Blocking I/O:
    ``_sync_fetch`` uses ``urllib.request.urlopen`` which performs **blocking**
    socket I/O.  Each request runs on a thread of its own, so the event loop is
    not stalled.  A request that a limit gave up on keeps its thread until it
    ends.  For many requests at once, swap ``_sync_fetch`` for an
    ``aiohttp``/``httpx`` backend.
"""

from __future__ import annotations

import asyncio
import contextvars
import inspect
import json
import importlib.util
import os
import random
import socket
import sys
import threading
from dataclasses import dataclass, field, replace
from enum import Enum
from http.client import IncompleteRead
from typing import (
    Any, Awaitable, Callable, Dict, List, Literal,
    Optional, Tuple, TypeVar, Union,
)
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

T = TypeVar('T')
E = TypeVar('E')

# ── Import L2 Result types ──────────────────────────────────────────────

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


# ── Result subtypes with method interface ────────────────────────────────

@dataclass(frozen=True)
class Ok(_BaseOk):
    """Success result with method interface."""

    def is_ok(self) -> bool:
        return True

    def is_err(self) -> bool:
        return False

    def unwrap(self) -> Any:
        return self.value

    def unwrap_err(self) -> Any:
        raise ValueError("Called unwrap_err on Ok result")


@dataclass(frozen=True)
class Err(_BaseErr):
    """Error result with method interface."""

    def is_ok(self) -> bool:
        return False

    def is_err(self) -> bool:
        return True

    def unwrap(self) -> Any:
        raise ValueError(f"Called unwrap on Err result: {self.error}")

    def unwrap_err(self) -> Any:
        return self.error


# ── Error types ──────────────────────────────────────────────────────────

class FetchErrorType(Enum):
    """Classification of fetch errors."""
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


# ── Backoff / Options ────────────────────────────────────────────────────

BackoffStrategy = Literal["exponential", "linear", "constant"]

_RETRYABLE_STATUS_CODES = frozenset(range(500, 600))


@dataclass
class RetryOptions:
    """Configuration for retry behaviour.

    Args:
        attempts: Total number of attempts (>= 1).
        backoff: Strategy — ``"exponential"``, ``"linear"``, or ``"constant"``.
        base_delay: Base delay in seconds before the first retry.
        max_delay: Maximum delay cap in seconds.
        jitter: When ``True``, add random jitter to prevent thundering herd.
    """
    attempts: int = 3
    backoff: BackoffStrategy = "exponential"
    base_delay: float = 1.0
    max_delay: float = 60.0
    jitter: bool = True

    def get_delay(self, attempt: int) -> float:
        """Calculate delay for *attempt* (1-based)."""
        if self.backoff == "exponential":
            delay = self.base_delay * (2 ** (attempt - 1))
        elif self.backoff == "linear":
            delay = self.base_delay * attempt
        else:
            delay = self.base_delay

        delay = min(delay, self.max_delay)

        if self.jitter:
            delay *= 0.5 + random.random() * 0.5

        return delay


@dataclass
class FetchOptions:
    """Options for fetch operations."""
    timeout: Optional[float] = 30.0
    #: One limit, in seconds, over the whole chain of attempts and pauses. None: no such limit.
    total_timeout: Optional[float] = None
    headers: Optional[Dict[str, str]] = None
    method: str = "GET"
    body: Optional[Union[str, bytes, Dict[str, Any]]] = None
    json_body: Optional[Dict[str, Any]] = None
    retry: Optional[RetryOptions] = field(default_factory=RetryOptions)
    follow_redirects: bool = True
    validate_response: Optional[Callable[[Any], bool]] = None
    response_format: Literal["json", "text", "bytes"] = "json"


@dataclass(frozen=True)
class FetchResponse:
    """Successful response data."""
    data: Any
    status: int
    headers: Dict[str, str]
    url: str


FetchResult = Union[Ok, Err]
AsyncFetchResult = Awaitable[FetchResult]


# ── Helpers ──────────────────────────────────────────────────────────────

def _merge_headers(base: Optional[Dict[str, str]]) -> Dict[str, str]:
    return dict(base) if base else {}


def _prepare_request_data(
    options: FetchOptions,
) -> Tuple[Optional[bytes], Dict[str, str]]:
    """Build request body bytes and merged headers."""
    headers = _merge_headers(options.headers)
    data: Optional[bytes] = None

    if options.json_body is not None:
        data = json.dumps(options.json_body).encode('utf-8')
        headers.setdefault('Content-Type', 'application/json')
    elif options.body is not None:
        if isinstance(options.body, dict):
            data = json.dumps(options.body).encode('utf-8')
            headers.setdefault('Content-Type', 'application/json')
        elif isinstance(options.body, str):
            data = options.body.encode('utf-8')
        else:
            data = options.body

    return data, headers


def _is_retryable(err: FetchError) -> bool:
    """Determine whether a fetch error should be retried."""
    if err.type == FetchErrorType.VALIDATION:
        return False
    if err.type == FetchErrorType.HTTP_ERROR:
        return err.status_code is not None and err.status_code in _RETRYABLE_STATUS_CODES
    return True


# ── Redirects ────────────────────────────────────────────────────────────

#: The headers that may follow a redirect to another place; every other may carry a credential.
_GO_ANYWHERE = {'accept', 'accept-language', 'content-type', 'user-agent'}


def is_web_url(url: str) -> bool:
    """Whether a URL is http or https, the only ones fetched (as in TypeScript and Go)."""
    return urlsplit(url).scheme.lower() in ('http', 'https')


def _same_place(a: str, b: str) -> bool:
    """The same scheme, host and port; or the same host, from http to https on their usual ports."""
    def place(url: str) -> Tuple[str, Optional[str], Optional[int]]:
        u = urlsplit(url)
        return u.scheme.lower(), u.hostname, u.port or {'http': 80, 'https': 443}.get(u.scheme.lower())
    try:
        x, y = place(a), place(b)
    except ValueError:  # a port that is no number: no place at all
        return False
    return x == y or (x[1] == y[1] and x[0::2] == ('http', 80) and y[0::2] == ('https', 443))


class _CarefulRedirects(HTTPRedirectHandler):
    """Follows a redirect, but the caller's headers do not go along to another place. Until
    25 Dec 2026 urllib sent them all, the Authorization header and any API key among them, to
    whatever host the answer named."""

    def __init__(self, follow: bool) -> None:
        self._follow = follow

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        if not self._follow:
            fp.close()  # the 3xx is the answer; nobody reads its body
            return None
        if not is_web_url(newurl):  # urllib would follow one to ftp: too
            fp.close()
            raise URLError('only http and https URLs are fetched')
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None and not _same_place(req.full_url, newurl):
            new.headers = {k: v for k, v in new.headers.items() if k.lower() in _GO_ANYWHERE}
        return new


def open_url(req: Request, timeout: Optional[float], follow_redirects: bool = True) -> Any:
    """``urllib``'s urlopen, for http and https only, with careful redirects."""
    if not is_web_url(req.full_url):
        raise URLError('only http and https URLs are fetched')
    return build_opener(_CarefulRedirects(follow_redirects)).open(req, timeout=timeout)


# ── Core sync fetch ──────────────────────────────────────────────────────

def _sync_fetch(url: str, options: FetchOptions) -> FetchResult:
    """Synchronous fetch using ``urllib`` — returns ``Ok`` or ``Err``."""
    # Until 25 Dec 2026 a file: URL read a file of this machine.
    if not is_web_url(url):
        return Err(FetchError(type=FetchErrorType.VALIDATION, message='Only http and https URLs are fetched', url=url))
    try:
        data, headers = _prepare_request_data(options)
        req = Request(url, data=data, headers=headers)
        req.get_method = lambda: options.method

        with open_url(req, options.timeout, options.follow_redirects) as resp:
            raw = resp.read()
            resp_headers = dict(resp.headers)
            status = resp.getcode()

            try:
                if options.response_format == "json":
                    parsed = json.loads(raw.decode('utf-8'))
                elif options.response_format == "text":
                    parsed = raw.decode('utf-8')
                else:
                    parsed = raw
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                return Err(FetchError(
                    type=FetchErrorType.PARSE_ERROR,
                    message=f"Failed to parse response as {options.response_format}: {exc}",
                    status_code=status,
                    url=url,
                    original_error=exc,
                ))

            if options.validate_response is not None and options.response_format == "json":
                try:
                    if not options.validate_response(parsed):
                        return Err(FetchError(
                            type=FetchErrorType.VALIDATION,
                            message="Response validation failed",
                            status_code=status,
                            url=url,
                        ))
                except Exception as exc:
                    return Err(FetchError(
                        type=FetchErrorType.VALIDATION,
                        message=f"Response validation error: {exc}",
                        status_code=status,
                        url=url,
                        original_error=exc,
                    ))

            return Ok(FetchResponse(data=parsed, status=status, headers=resp_headers, url=url))

    except HTTPError as exc:
        return Err(FetchError(
            type=FetchErrorType.HTTP_ERROR,
            message=f"HTTP {exc.code}: {exc.reason}",
            status_code=exc.code,
            url=url,
            original_error=exc,
        ))
    except URLError as exc:
        return Err(FetchError(
            type=FetchErrorType.NETWORK,
            message=f"Network error: {exc.reason}",
            url=url,
            original_error=exc,
        ))
    except socket.timeout as exc:
        return Err(FetchError(
            type=FetchErrorType.TIMEOUT,
            message=f"Socket timeout for {url}",
            url=url,
            original_error=exc,
        ))
    except (OSError, IncompleteRead) as exc:
        # The connection was made and then broke: closed without an answer, or in the middle of the
        # body. urllib raises these as they are, and until 25 Dec 2026 they came out as UNKNOWN.
        return Err(FetchError(
            type=FetchErrorType.NETWORK,
            message=f"Network error: {exc}",
            url=url,
            original_error=exc,
        ))
    except Exception as exc:
        return Err(FetchError(
            type=FetchErrorType.UNKNOWN,
            message=f"Unexpected error: {exc}",
            url=url,
            original_error=exc,
        ))


# ── Async fetcher ────────────────────────────────────────────────────────

def _on_thread(work: Callable[[], T]) -> "asyncio.Future[T]":
    """Run *work* on a daemon thread of its own; a future of its result or its error.

    Not the event loop's pool (``asyncio.to_thread``): requests given up on at a limit filled it, and
    the next fetch "timed out" without having been sent; and ``asyncio.run`` waits for that pool on
    the way out, so a hanging request held the caller past the limit (until 25 Dec 2026).
    """
    loop, context = asyncio.get_running_loop(), contextvars.copy_context()
    future: "asyncio.Future[T]" = loop.create_future()

    def _settle(result: Any, error: Optional[BaseException]) -> None:
        if future.done():  # the limit passed and nobody waits: the late answer is dropped
            return
        if error is None:
            future.set_result(result)
        else:
            future.set_exception(error)

    def _run() -> None:
        result, error = None, None
        try:
            result = context.run(work)
        except BaseException as exc:  # noqa: BLE001 - handed to the caller, unchanged
            error = exc
        try:
            loop.call_soon_threadsafe(_settle, result, error)
        except RuntimeError:  # the loop is closed: nobody waits any more
            pass

    threading.Thread(target=_run, daemon=True).start()
    return future


async def fetcher(url: str, options: Optional[FetchOptions] = None) -> FetchResult:
    """Fetch data with built-in resilience (retry, timeout, error handling).

    Args:
        url: URL to fetch from.
        options: Fetch configuration.

    Returns:
        ``Ok(FetchResponse)`` on success, ``Err(FetchError)`` on failure.
    """
    if options is None:
        options = FetchOptions()

    async def _single_attempt() -> FetchResult:
        # The request blocks, so it runs on a thread. Until 24 Nov 2026 it ran on the event
        # loop: the limit below could not fire while it blocked, and fetch_all ran its
        # fetches one after the other whatever "concurrency" said.
        result = await _on_thread(lambda: _sync_fetch(url, options))
        if inspect.isawaitable(result):
            result = await result
        return result

    async def _attempt_with_timeout() -> FetchResult:
        if options.timeout:
            # The limit is read from the wait, not from the kind of error (level 1 timeout, S12).
            pending = asyncio.ensure_future(_single_attempt())
            done, _ = await asyncio.wait({pending}, timeout=options.timeout)
            if not done:
                pending.cancel()
                return Err(FetchError(
                    type=FetchErrorType.TIMEOUT,
                    message=f"Request timed out after {options.timeout}s",
                    url=url,
                ))
            return pending.result()
        return await _single_attempt()

    if options.total_timeout:
        # One limit over the whole chain of attempts and pauses. `timeout` stays the limit on
        # each attempt. When this one passes, no further attempt is started.
        chain = asyncio.ensure_future(fetcher(url, replace(options, total_timeout=None)))
        done, _ = await asyncio.wait({chain}, timeout=options.total_timeout)
        if not done:
            chain.cancel()
            return Err(FetchError(
                type=FetchErrorType.TIMEOUT,
                message=f"Request chain timed out after {options.total_timeout}s",
                url=url,
            ))
        return chain.result()

    retry_opts = options.retry
    max_attempts = retry_opts.attempts if retry_opts and retry_opts.attempts > 1 else 1
    last_error: Optional[FetchError] = None
    for attempt in range(1, max_attempts + 1):
        result = await _attempt_with_timeout()

        if result.is_ok():
            return result

        last_error = result.unwrap_err()

        if not _is_retryable(last_error):
            return Err(last_error)

        if attempt < max_attempts and retry_opts is not None:
            delay = retry_opts.get_delay(attempt)
            await asyncio.sleep(delay)

    if max_attempts > 1 and last_error is not None:
        return Err(FetchError(
            type=FetchErrorType.RETRY_EXHAUSTED,
            message=f"All {max_attempts} attempts failed. Last error: {last_error.message}",
            url=url,
            attempt=max_attempts,
            original_error=last_error,
        ))

    return Err(last_error) if last_error else Err(FetchError(
        type=FetchErrorType.UNKNOWN, message="Unknown error", url=url,
    ))


# ── retry / timeout / map_response / fallback ───────────────────────────

async def retry(
    async_fn: Callable[[], Awaitable[FetchResult]],
    options: Optional[RetryOptions] = None,
) -> FetchResult:
    """Retry an async function with configurable backoff.

    Args:
        async_fn: Async callable returning a ``Result``.
        options: Retry configuration.

    Returns:
        First successful result, or the final error.
    """
    opts = options or RetryOptions()
    attempts = max(1, opts.attempts)  # one attempt is always made, as in `fetcher`
    last_error: Any = None

    for attempt in range(1, attempts + 1):
        try:
            result = await async_fn()
            if result.is_ok():
                return result
            last_error = result.unwrap_err()
        except Exception as exc:
            last_error = exc

        if attempt < attempts:
            await asyncio.sleep(opts.get_delay(attempt))

    return Err(last_error)


async def timeout(awaitable: Awaitable[T], timeout_seconds: float) -> FetchResult:
    """Add a timeout to any awaitable operation.

    Returns:
        ``Ok(value)`` on success, ``Err(TimeoutError)`` on timeout.
    """
    # The limit is read from the wait, not from the kind of error: an operation that fails in
    # time with its own TimeoutError comes out as that error (level 1 timeout, S12).
    pending = asyncio.ensure_future(awaitable)
    done, _ = await asyncio.wait({pending}, timeout=timeout_seconds)
    if not done:
        pending.cancel()
        return Err(asyncio.TimeoutError(f"Operation timed out after {timeout_seconds}s"))
    try:
        return Ok(pending.result())
    except Exception as exc:
        return Err(exc)


def map_response(
    result: FetchResult,
    transform_fn: Callable[[Any], T],
) -> FetchResult:
    """Transform response data if *result* is ``Ok``.

    Args:
        result: Result from a fetch operation.
        transform_fn: Applied to ``response.data`` on success.

    Returns:
        ``Ok(transformed)`` or the original ``Err``.
    """
    if result.is_ok():
        response = result.unwrap()
        try:
            transformed = transform_fn(response.data)
            return Ok(transformed)
        except Exception as exc:
            return Err(FetchError(
                type=FetchErrorType.VALIDATION,
                message=f"Response transformation failed: {exc}",
                status_code=getattr(response, 'status', None),
                url=getattr(response, 'url', None),
                original_error=exc,
            ))
    return Err(result.unwrap_err())


async def fallback(
    primary: Awaitable[FetchResult],
    secondary: Awaitable[FetchResult],
) -> FetchResult:
    """Try *primary*; if it fails, try *secondary*.

    Args:
        primary: First async operation.
        secondary: Fallback async operation.

    Returns:
        Whichever result succeeds first (primary preferred).
    """
    try:
        primary_result = await primary
    except BaseException:
        _close_unused(secondary)
        raise
    if primary_result.is_ok():
        # Until 29 Nov 2026 the unused fallback was left as it was: a coroutine never awaited,
        # which Python warns about when it is collected.
        _close_unused(secondary)
        return primary_result
    return await secondary


def _close_unused(aw: Awaitable[Any]) -> None:
    """Close a coroutine that will not be awaited, so that it is not left pending."""
    if inspect.iscoroutine(aw):
        aw.close()


# ── Concurrent fetch ─────────────────────────────────────────────────────

async def fetch_all(
    urls: List[str],
    options: Optional[FetchOptions] = None,
    concurrency: int = 5,
) -> List[FetchResult]:
    """Fetch multiple URLs concurrently with a concurrency limit.

    Args:
        urls: URLs to fetch.
        options: Shared fetch options.
        concurrency: Maximum concurrent requests.

    Returns:
        List of results in the same order as *urls*.
    """
    semaphore = asyncio.Semaphore(concurrency)

    async def _bounded(url: str, idx: int) -> Tuple[int, FetchResult]:
        async with semaphore:
            return idx, await fetcher(url, options)

    tasks = [_bounded(url, i) for i, url in enumerate(urls)]
    raw = await asyncio.gather(*tasks, return_exceptions=True)

    results: List[FetchResult] = [None] * len(urls)  # type: ignore[list-item]
    for item in raw:
        if isinstance(item, Exception):
            err_result = Err(FetchError(
                type=FetchErrorType.UNKNOWN,
                message=f"Task execution failed: {item}",
                original_error=item,
            ))
            for i, r in enumerate(results):
                if r is None:
                    results[i] = err_result
                    break
        else:
            idx, result = item
            results[idx] = result

    return results


# ── Convenience helpers ──────────────────────────────────────────────────

async def get_json(
    url: str,
    headers: Optional[Dict[str, str]] = None,
    timeout: Optional[float] = 30.0,
) -> FetchResult:
    """Convenience: JSON GET request."""
    return await fetcher(url, FetchOptions(
        method="GET", headers=headers, response_format="json", timeout=timeout,
    ))


async def post_json(
    url: str,
    data: Dict[str, Any],
    headers: Optional[Dict[str, str]] = None,
    timeout: Optional[float] = 30.0,
) -> FetchResult:
    """Convenience: JSON POST request."""
    return await fetcher(url, FetchOptions(
        method="POST", json_body=data, headers=headers,
        response_format="json", timeout=timeout,
    ))


async def put_json(
    url: str,
    data: Dict[str, Any],
    headers: Optional[Dict[str, str]] = None,
    timeout: Optional[float] = 30.0,
) -> FetchResult:
    """Convenience: JSON PUT request."""
    return await fetcher(url, FetchOptions(
        method="PUT", json_body=data, headers=headers,
        response_format="json", timeout=timeout,
    ))


async def delete_request(
    url: str,
    headers: Optional[Dict[str, str]] = None,
    timeout: Optional[float] = 30.0,
) -> FetchResult:
    """Convenience: DELETE request."""
    return await fetcher(url, FetchOptions(
        method="DELETE", headers=headers, response_format="json", timeout=timeout,
    ))


# ── Mock fetcher for testing ─────────────────────────────────────────────

class MockFetcher:
    """Mock fetcher for testing and development."""

    def __init__(self) -> None:
        self.responses: Dict[str, Any] = {}
        self.call_count: Dict[str, int] = {}

    def set_response(
        self,
        url: str,
        response_data: Any,
        status: int = 200,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        """Configure a mock response for *url*."""
        self.responses[url] = {
            'data': response_data,
            'status': status,
            'headers': headers or {},
        }

    def set_error(
        self,
        url: str,
        error_type: FetchErrorType,
        message: str,
        status_code: Optional[int] = None,
    ) -> None:
        """Configure a mock error for *url*."""
        self.responses[url] = FetchError(
            type=error_type, message=message, status_code=status_code, url=url,
        )

    async def fetch(self, url: str, options: Optional[FetchOptions] = None) -> FetchResult:
        """Perform mock fetch."""
        self.call_count[url] = self.call_count.get(url, 0) + 1

        if url not in self.responses:
            return Err(FetchError(
                type=FetchErrorType.NETWORK,
                message=f"Mock: No response configured for {url}",
                url=url,
            ))

        resp = self.responses[url]
        if isinstance(resp, FetchError):
            return Err(resp)

        await asyncio.sleep(0.001)
        return Ok(FetchResponse(
            data=resp['data'], status=resp['status'],
            headers=resp['headers'], url=url,
        ))

    def get_call_count(self, url: str) -> int:
        """Return the number of calls made to *url*."""
        return self.call_count.get(url, 0)


__all__ = [
    'Result', 'Ok', 'Err',
    'FetchError', 'FetchErrorType', 'FetchResponse', 'FetchOptions', 'RetryOptions',
    'fetcher', 'retry', 'timeout', 'map_response', 'fallback', 'fetch_all',
    'get_json', 'post_json', 'put_json', 'delete_request',
    'MockFetcher',
]
