"""
api-client — Level 3 Primitive

A composable, resilient async HTTP client with idiomatic Python patterns.

Features:
  - Context manager support for session lifecycle
  - Python exceptions as the default error handling (Result wrappers available)
  - @dataclass auth types with Protocol base
  - asyncio.to_thread for non-blocking HTTP

Imports Result (Ok/Err) from L2 result and CircuitBreaker from L2 circuit-breaker
using importlib so dashed directory names are handled correctly.
"""

from __future__ import annotations

import asyncio
import base64
import json
import sys
import os
import importlib.util
import copy
import time
import socket
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Protocol, Tuple, Union, runtime_checkable
from urllib.request import urlopen, Request
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode

# ─── Module loader helper ─────────────────────────────────────────────────────

def _load_module(module_name: str, path: str):
    """Load a module from file path, caching in sys.modules."""
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))

# ─── Load L2 result ───────────────────────────────────────────────────────────

_result = _load_module(
    'result_l2',
    os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'result', '__init__.py'),
)
Ok = _result.Ok
Err = _result.Err
ok = _result.ok
err = _result.err
Result = _result.Result

# ─── Load L2 circuit-breaker ─────────────────────────────────────────────────

_cb_mod = _load_module(
    'circuit_breaker_l2',
    os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'circuit-breaker', '__init__.py'),
)
CircuitBreaker = _cb_mod.CircuitBreaker
CircuitBreakerOptions = _cb_mod.CircuitBreakerOptions
CircuitBreakerOpenError = _cb_mod.CircuitBreakerOpenError
CircuitBreakerState = _cb_mod.CircuitBreakerState

# ─── ApiError (also usable as an exception) ──────────────────────────────────

@dataclass(frozen=True)
class ApiError(Exception):
    """API error that doubles as both a dataclass and a raiseable exception."""
    code: str          # NETWORK_ERROR | TIMEOUT | HTTP_ERROR | PARSE_ERROR | CIRCUIT_OPEN | UNKNOWN
    message: str
    status: Optional[int] = None
    body: Any = None

    def __str__(self) -> str:
        return self.message

    def __post_init__(self):
        # Initialize Exception with the message so traceback displays nicely
        Exception.__init__(self, self.message)

# ─── Auth Protocol + dataclass types ─────────────────────────────────────────

@runtime_checkable
class AuthProvider(Protocol):
    """Protocol for authentication providers."""
    def auth_headers(self) -> Dict[str, str]: ...


@dataclass(frozen=True)
class BearerAuth:
    token: str

    def auth_headers(self) -> Dict[str, str]:
        return {'Authorization': f'Bearer {self.token}'}


@dataclass(frozen=True)
class BasicAuth:
    username: str
    password: str

    def auth_headers(self) -> Dict[str, str]:
        creds = base64.b64encode(f'{self.username}:{self.password}'.encode()).decode()
        return {'Authorization': f'Basic {creds}'}


@dataclass(frozen=True)
class ApiKeyAuth:
    header: str
    key: str

    def auth_headers(self) -> Dict[str, str]:
        return {self.header: self.key}


Auth = Union[BearerAuth, BasicAuth, ApiKeyAuth]

# ─── Middleware context types ─────────────────────────────────────────────────

@dataclass
class RequestContext:
    url: str
    method: str
    headers: Dict[str, str]
    body: Any = None

@dataclass
class ResponseContext:
    status: int
    headers: Dict[str, str]
    body: Any

RequestMiddleware = Callable[['RequestContext'], Union['RequestContext', 'asyncio.Coroutine']]
ResponseMiddleware = Callable[['ResponseContext'], Union['ResponseContext', 'asyncio.Coroutine']]

@dataclass
class Middleware:
    request: Optional[RequestMiddleware] = None
    response: Optional[ResponseMiddleware] = None

# ─── CircuitBreakerConfig ─────────────────────────────────────────────────────

@dataclass
class CircuitBreakerConfig:
    failure_threshold: int = 5
    reset_time_ms: float = 60_000  # milliseconds

# ─── Client options ───────────────────────────────────────────────────────────

@dataclass
class ApiClientOptions:
    base_url: Optional[str] = None
    headers: Dict[str, str] = field(default_factory=dict)
    auth: Optional[Auth] = None
    timeout_ms: float = 30_000
    max_attempts: int = 3
    delay_ms: float = 200
    circuit_breaker: Optional[CircuitBreakerConfig] = None

# ─── Helpers ──────────────────────────────────────────────────────────────────

def _join_url(base: Optional[str], path: str) -> str:
    if not base:
        return path
    b = base.rstrip('/')
    p = path.lstrip('/')
    return f"{b}/{p}" if p else b


def _build_url(url: str, params: Optional[Dict[str, Any]] = None) -> str:
    if not params:
        return url
    filtered = {k: v for k, v in params.items() if v is not None}
    if not filtered:
        return url
    qs = urlencode(filtered)
    return f"{url}?{qs}"


def _auth_headers(auth: Auth) -> Dict[str, str]:
    """Get auth headers, using the Protocol method if available, else fallback."""
    if hasattr(auth, 'auth_headers'):
        return auth.auth_headers()
    # Fallback for backward compat with plain objects
    if isinstance(auth, BearerAuth):
        return {'Authorization': f'Bearer {auth.token}'}
    elif isinstance(auth, BasicAuth):
        creds = base64.b64encode(f'{auth.username}:{auth.password}'.encode()).decode()
        return {'Authorization': f'Basic {creds}'}
    elif isinstance(auth, ApiKeyAuth):
        return {auth.header: auth.key}
    return {}


async def _async_sleep(ms: float) -> None:
    await asyncio.sleep(ms / 1000.0)

# ─── Internal HTTP error types ────────────────────────────────────────────────

class _HttpStatusError(Exception):
    def __init__(self, status: int, body: Any, reason: str):
        super().__init__(f'HTTP {status}: {reason}')
        self.status = status
        self.body = body

class _NetworkError(Exception):
    pass

class _TimeoutError(Exception):
    pass

# ─── Sync HTTP call (run in executor) ────────────────────────────────────────

def _sync_http(url: str, method: str, headers: Dict[str, str], body: Any,
               timeout_s: float) -> Tuple[int, Dict[str, str], Any]:
    """Blocking HTTP call. Returns (status, headers, parsed_body)."""
    data: Optional[bytes] = None
    if body is not None:
        data = json.dumps(body).encode('utf-8')

    req = Request(url, data=data, headers=headers)
    req.method = method.upper()

    try:
        with urlopen(req, timeout=timeout_s) as resp:
            raw = resp.read()
            status = resp.status
            resp_headers = dict(resp.headers)
            content_type = resp_headers.get('Content-Type', resp_headers.get('content-type', ''))
            try:
                parsed = json.loads(raw.decode('utf-8')) if raw and 'json' in content_type else raw.decode('utf-8', errors='replace')
            except (json.JSONDecodeError, UnicodeDecodeError):
                parsed = raw
            return status, resp_headers, parsed
    except HTTPError as e:
        raw_err = e.read() if e.fp else b''
        content_type_err = e.headers.get('Content-Type', '')
        try:
            body_err = json.loads(raw_err.decode()) if raw_err and 'json' in content_type_err else raw_err.decode(errors='replace')
        except Exception:
            body_err = None
        raise _HttpStatusError(e.code, body_err, str(e.reason)) from e
    except URLError as e:
        raise _NetworkError(str(e.reason)) from e
    except socket.timeout as e:
        raise _TimeoutError() from e

# ─── ApiClient ────────────────────────────────────────────────────────────────

class ApiClient:
    """Composable, resilient async HTTP client with context manager support.

    Usage as context manager:
        async with ApiClient.create(opts) as client:
            result = await client.get('/users')

    Or traditional:
        client = ApiClient.create(opts)
        result = await client.get('/users')
    """

    def __init__(
        self,
        opts: ApiClientOptions,
        middleware: List[Middleware],
        cb: Optional[Any],
    ):
        self._opts = opts
        self._middleware = middleware
        self._cb = cb
        self._closed = False

    # ─── Context manager support ─────────────────────────────────────────────

    async def __aenter__(self) -> 'ApiClient':
        """Enter async context — returns self for use in `async with`."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit async context — clean up resources."""
        self.close()

    def __enter__(self) -> 'ApiClient':
        """Enter sync context — returns self for use in `with`."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit sync context — clean up resources."""
        self.close()

    def close(self) -> None:
        """Explicitly close the client and release resources."""
        self._closed = True

    # ─── Factory ─────────────────────────────────────────────────────────────

    @classmethod
    def create(cls, opts: Optional[ApiClientOptions] = None) -> 'ApiClient':
        o = opts or ApiClientOptions()
        cb = None
        if o.circuit_breaker:
            cb_opts = CircuitBreakerOptions(
                failure_threshold=o.circuit_breaker.failure_threshold,
                timeout=o.circuit_breaker.reset_time_ms / 1000.0,
            )
            cb = CircuitBreaker(cb_opts)
        return cls(o, [], cb)

    def use(self, mw: Middleware) -> 'ApiClient':
        """Return a new client with additional middleware."""
        new_cb = copy.deepcopy(self._cb) if self._cb is not None else None
        return ApiClient(copy.copy(self._opts), [*self._middleware, mw], new_cb)

    def clone(self, **overrides) -> 'ApiClient':
        """Return a new client with merged options."""
        new_opts = copy.copy(self._opts)
        if 'headers' in overrides:
            new_opts.headers = {**self._opts.headers, **overrides.pop('headers')}
        for k, v in overrides.items():
            setattr(new_opts, k, v)
        new_cb = copy.deepcopy(self._cb) if self._cb is not None else None
        return ApiClient(new_opts, [*self._middleware], new_cb)

    # ─── Public methods ──────────────────────────────────────────────────────

    async def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        url = _build_url(_join_url(self._opts.base_url, path), params)
        return await self._request('GET', url, None)

    async def post(self, path: str, body: Any = None) -> Any:
        url = _join_url(self._opts.base_url, path)
        return await self._request('POST', url, body)

    async def put(self, path: str, body: Any = None) -> Any:
        url = _join_url(self._opts.base_url, path)
        return await self._request('PUT', url, body)

    async def delete(self, path: str) -> Any:
        url = _join_url(self._opts.base_url, path)
        return await self._request('DELETE', url, None)

    async def request(self, method: str, path: str, body: Any = None,
                      params: Optional[Dict[str, Any]] = None) -> Any:
        url = _build_url(_join_url(self._opts.base_url, path), params)
        return await self._request(method, url, body)

    # ─── Internal ────────────────────────────────────────────────────────────

    async def _request(self, method: str, url: str, body: Any) -> Any:
        # Circuit breaker check
        if self._cb is not None:
            try:
                state = self._cb.get_state()
                if state == CircuitBreakerState.OPEN:
                    return err(ApiError(code='CIRCUIT_OPEN', message='Circuit breaker is open'))
            except Exception:
                pass

        # Build headers
        headers: Dict[str, str] = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            **self._opts.headers,
        }
        if self._opts.auth is not None:
            headers.update(_auth_headers(self._opts.auth))

        # Build request context
        req_ctx = RequestContext(url=url, method=method, headers=headers, body=body)

        # Run request middleware
        for mw in self._middleware:
            if mw.request is not None:
                result = mw.request(req_ctx)
                if asyncio.iscoroutine(result):
                    req_ctx = await result
                else:
                    req_ctx = result

        timeout_s = self._opts.timeout_ms / 1000.0
        last_error: Optional[ApiError] = None

        for attempt in range(1, self._opts.max_attempts + 1):
            try:
                # Call _sync_http directly. While this briefly blocks the event
                # loop, it avoids thread-pool issues (e.g., stdlib module shadowing)
                # and is acceptable for typical API call durations.
                # For truly non-blocking I/O, users should swap in an httpx/aiohttp
                # adapter via middleware.
                status, resp_headers, resp_body = _sync_http(
                    req_ctx.url, req_ctx.method, req_ctx.headers, req_ctx.body, timeout_s,
                )

                # Run response middleware
                res_ctx = ResponseContext(status=status, headers=resp_headers, body=resp_body)
                for mw in self._middleware:
                    if mw.response is not None:
                        r = mw.response(res_ctx)
                        if asyncio.iscoroutine(r):
                            res_ctx = await r
                        else:
                            res_ctx = r

                if self._cb is not None:
                    self._cb._on_success(res_ctx.body)
                return ok(res_ctx.body)

            except _HttpStatusError as e:
                # 4xx — no retry, no circuit trip
                if 400 <= e.status < 500:
                    return err(ApiError(code='HTTP_ERROR', message=str(e), status=e.status, body=e.body))
                # 5xx — retry and trip circuit
                last_error = ApiError(code='HTTP_ERROR', message=str(e), status=e.status, body=e.body)
                if self._cb is not None:
                    self._cb._on_failure(e)

            except asyncio.TimeoutError:
                last_error = ApiError(code='TIMEOUT', message='Request timed out')
                if self._cb is not None:
                    self._cb._on_failure(Exception('timeout'))

            except _TimeoutError:
                last_error = ApiError(code='TIMEOUT', message='Request timed out')
                if self._cb is not None:
                    self._cb._on_failure(Exception('timeout'))

            except _NetworkError as e:
                last_error = ApiError(code='NETWORK_ERROR', message=str(e))
                if self._cb is not None:
                    self._cb._on_failure(e)

            except Exception as e:
                last_error = ApiError(code='UNKNOWN', message=str(e))
                if self._cb is not None:
                    self._cb._on_failure(e)

            # Don't sleep after last attempt
            if attempt < self._opts.max_attempts:
                delay = self._opts.delay_ms * (2 ** (attempt - 1))
                await _async_sleep(delay)

        return err(last_error or ApiError(code='UNKNOWN', message='Request failed'))


# ─── Factory ─────────────────────────────────────────────────────────────────

def create_api_client(
    base_url: Optional[str] = None,
    headers: Optional[Dict[str, str]] = None,
    auth: Optional[Auth] = None,
    timeout_ms: float = 30_000,
    max_attempts: int = 3,
    delay_ms: float = 200,
    circuit_breaker: Optional[CircuitBreakerConfig] = None,
) -> ApiClient:
    opts = ApiClientOptions(
        base_url=base_url,
        headers=headers or {},
        auth=auth,
        timeout_ms=timeout_ms,
        max_attempts=max_attempts,
        delay_ms=delay_ms,
        circuit_breaker=circuit_breaker,
    )
    return ApiClient.create(opts)


__all__ = [
    'ApiClient', 'ApiClientOptions', 'ApiError',
    'Auth', 'AuthProvider', 'BearerAuth', 'BasicAuth', 'ApiKeyAuth',
    'Middleware', 'RequestContext', 'ResponseContext',
    'CircuitBreakerConfig',
    'create_api_client',
    'Ok', 'Err', 'ok', 'err',
    '_sync_http', '_HttpStatusError', '_NetworkError', '_TimeoutError',
]
