"""
api-client — Level 3 Primitive

A composable, resilient async HTTP client with idiomatic Python patterns.

Features:
  - Context manager support for session lifecycle
  - Result-based error handling (Ok/Err) — never raises on HTTP errors
  - @dataclass auth types with Protocol base
  - Retry with exponential backoff on transient (5xx/network) errors
  - Circuit breaker wraps all calls

Imports Result (Ok/Err) from L2 result and CircuitBreaker from L2
circuit-breaker using importlib so dashed directory names are handled.
"""

from __future__ import annotations

import asyncio
import base64
import copy
import json
import os
import socket
import sys
import importlib.util
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Protocol, Tuple, Union, runtime_checkable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

# ── Module loader ────────────────────────────────────────────────────────

def _load_module(module_name: str, path: str):
    """Load a module from *path*, caching in ``sys.modules``."""
    if module_name in sys.modules:
        return sys.modules[module_name]
    spec = importlib.util.spec_from_file_location(module_name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = mod
    spec.loader.exec_module(mod)
    return mod


_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))

# ── Load L2 result ───────────────────────────────────────────────────────

_result = _load_module(
    'result_l2',
    os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'result', '__init__.py'),
)
Ok = _result.Ok
Err = _result.Err
ok = _result.ok
err = _result.err
Result = _result.Result

# ── Load L2 circuit-breaker ──────────────────────────────────────────────

_cb_mod = _load_module(
    'circuit_breaker_l2',
    os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'circuit-breaker', '__init__.py'),
)
CircuitBreaker = _cb_mod.CircuitBreaker
CircuitBreakerOptions = _cb_mod.CircuitBreakerOptions
CircuitBreakerOpenError = _cb_mod.CircuitBreakerOpenError
CircuitBreakerState = _cb_mod.CircuitBreakerState

# ── ApiError ─────────────────────────────────────────────────────────────

@dataclass(frozen=True)
class ApiError(Exception):
    """API error that doubles as both a dataclass and a raiseable exception."""
    code: str
    message: str
    status: Optional[int] = None
    body: Any = None

    def __str__(self) -> str:
        return self.message

    def __post_init__(self) -> None:
        Exception.__init__(self, self.message)

# ── Auth ─────────────────────────────────────────────────────────────────

@runtime_checkable
class AuthProvider(Protocol):
    """Protocol for authentication providers."""
    def auth_headers(self) -> Dict[str, str]: ...


@dataclass(frozen=True)
class BearerAuth:
    """Bearer token authentication."""
    token: str
    def auth_headers(self) -> Dict[str, str]:
        return {'Authorization': f'Bearer {self.token}'}


@dataclass(frozen=True)
class BasicAuth:
    """HTTP Basic authentication."""
    username: str
    password: str
    def auth_headers(self) -> Dict[str, str]:
        creds = base64.b64encode(f'{self.username}:{self.password}'.encode()).decode()
        return {'Authorization': f'Basic {creds}'}


@dataclass(frozen=True)
class ApiKeyAuth:
    """API key header authentication."""
    header: str
    key: str
    def auth_headers(self) -> Dict[str, str]:
        return {self.header: self.key}


Auth = Union[BearerAuth, BasicAuth, ApiKeyAuth]

# ── Middleware types ─────────────────────────────────────────────────────

@dataclass
class RequestContext:
    """Mutable request context passed through middleware."""
    url: str
    method: str
    headers: Dict[str, str]
    body: Any = None


@dataclass
class ResponseContext:
    """Mutable response context passed through middleware."""
    status: int
    headers: Dict[str, str]
    body: Any


RequestMiddleware = Callable[['RequestContext'], Union['RequestContext', 'asyncio.Coroutine']]
ResponseMiddleware = Callable[['ResponseContext'], Union['ResponseContext', 'asyncio.Coroutine']]


@dataclass
class Middleware:
    """Request and/or response interceptor."""
    request: Optional[RequestMiddleware] = None
    response: Optional[ResponseMiddleware] = None

# ── Config ───────────────────────────────────────────────────────────────

@dataclass
class CircuitBreakerConfig:
    """Circuit breaker configuration for the client."""
    failure_threshold: int = 5
    reset_time_ms: float = 60_000


@dataclass
class ApiClientOptions:
    """Options for ``ApiClient``."""
    base_url: Optional[str] = None
    headers: Dict[str, str] = field(default_factory=dict)
    auth: Optional[Auth] = None
    timeout_ms: float = 30_000
    max_attempts: int = 3
    delay_ms: float = 200
    circuit_breaker: Optional[CircuitBreakerConfig] = None

# ── Helpers ──────────────────────────────────────────────────────────────

def _join_url(base: Optional[str], path: str) -> str:
    if not base:
        return path
    return f"{base.rstrip('/')}/{path.lstrip('/')}" if path else base.rstrip('/')


def _build_url(url: str, params: Optional[Dict[str, Any]] = None) -> str:
    if not params:
        return url
    filtered = {k: v for k, v in params.items() if v is not None}
    return f"{url}?{urlencode(filtered)}" if filtered else url


def _auth_headers(auth: Auth) -> Dict[str, str]:
    if hasattr(auth, 'auth_headers'):
        return auth.auth_headers()
    return {}

# ── Internal HTTP types ──────────────────────────────────────────────────

class _HttpStatusError(Exception):
    def __init__(self, status: int, body: Any, reason: str) -> None:
        super().__init__(f'HTTP {status}: {reason}')
        self.status = status
        self.body = body

class _NetworkError(Exception):
    pass

class _TimeoutError(Exception):
    pass

# ── Sync HTTP call ───────────────────────────────────────────────────────

def _sync_http(
    url: str, method: str, headers: Dict[str, str], body: Any, timeout_s: float,
) -> Tuple[int, Dict[str, str], Any]:
    """Blocking HTTP call. Returns ``(status, headers, parsed_body)``."""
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
            ct = resp_headers.get('Content-Type', resp_headers.get('content-type', ''))
            try:
                parsed = json.loads(raw.decode('utf-8')) if raw and 'json' in ct else raw.decode('utf-8', errors='replace')
            except (json.JSONDecodeError, UnicodeDecodeError):
                parsed = raw
            return status, resp_headers, parsed
    except HTTPError as exc:
        raw_err = exc.read() if exc.fp else b''
        ct_err = exc.headers.get('Content-Type', '')
        try:
            body_err = json.loads(raw_err.decode()) if raw_err and 'json' in ct_err else raw_err.decode(errors='replace')
        except Exception:
            body_err = None
        raise _HttpStatusError(exc.code, body_err, str(exc.reason)) from exc
    except URLError as exc:
        raise _NetworkError(str(exc.reason)) from exc
    except socket.timeout as exc:
        raise _TimeoutError() from exc

# ── ApiClient ────────────────────────────────────────────────────────────

class ApiClient:
    """Composable, resilient async HTTP client.

    All methods return ``Result`` — never raises on HTTP errors.

    Usage::

        async with ApiClient.create(opts) as client:
            result = await client.get('/users')
    """

    __slots__ = ('_opts', '_middleware', '_cb', '_closed')

    def __init__(self, opts: ApiClientOptions, middleware: List[Middleware], cb: Optional[Any]) -> None:
        self._opts = opts
        self._middleware = middleware
        self._cb = cb
        self._closed = False

    # ── Context managers ─────────────────────────────────────────────────

    async def __aenter__(self) -> ApiClient:
        return self

    async def __aexit__(self, *_: Any) -> None:
        self.close()

    def __enter__(self) -> ApiClient:
        return self

    def __exit__(self, *_: Any) -> None:
        self.close()

    def close(self) -> None:
        """Release resources."""
        self._closed = True

    # ── Factory ──────────────────────────────────────────────────────────

    @classmethod
    def create(cls, opts: Optional[ApiClientOptions] = None) -> ApiClient:
        """Create a new client from options."""
        o = opts or ApiClientOptions()
        cb = None
        if o.circuit_breaker is not None:
            cb = CircuitBreaker(CircuitBreakerOptions(
                failure_threshold=o.circuit_breaker.failure_threshold,
                timeout=o.circuit_breaker.reset_time_ms / 1000.0,
            ))
        return cls(o, [], cb)

    def use(self, mw: Middleware) -> ApiClient:
        """Return a **new** client with *mw* appended (immutable)."""
        return ApiClient(
            copy.copy(self._opts),
            [*self._middleware, mw],
            copy.deepcopy(self._cb) if self._cb is not None else None,
        )

    def clone(self, **overrides: Any) -> ApiClient:
        """Return a **new** client with merged options (immutable)."""
        new_opts = copy.copy(self._opts)
        if 'headers' in overrides:
            new_opts.headers = {**self._opts.headers, **overrides.pop('headers')}
        for k, v in overrides.items():
            setattr(new_opts, k, v)
        return ApiClient(
            new_opts, list(self._middleware),
            copy.deepcopy(self._cb) if self._cb is not None else None,
        )

    # ── HTTP verbs ───────────────────────────────────────────────────────

    async def get(self, path: str, params: Optional[Dict[str, Any]] = None) -> Any:
        return await self._request('GET', _build_url(_join_url(self._opts.base_url, path), params), None)

    async def post(self, path: str, body: Any = None) -> Any:
        return await self._request('POST', _join_url(self._opts.base_url, path), body)

    async def put(self, path: str, body: Any = None) -> Any:
        return await self._request('PUT', _join_url(self._opts.base_url, path), body)

    async def delete(self, path: str) -> Any:
        return await self._request('DELETE', _join_url(self._opts.base_url, path), None)

    async def request(self, method: str, path: str, body: Any = None, params: Optional[Dict[str, Any]] = None) -> Any:
        return await self._request(method, _build_url(_join_url(self._opts.base_url, path), params), body)

    # ── Core request logic ───────────────────────────────────────────────

    async def _request(self, method: str, url: str, body: Any) -> Any:
        # Circuit breaker gate
        if self._cb is not None:
            try:
                if self._cb.get_state() == CircuitBreakerState.OPEN:
                    return err(ApiError(code='CIRCUIT_OPEN', message='Circuit breaker is open'))
            except Exception:
                pass

        headers: Dict[str, str] = {
            'Content-Type': 'application/json',
            'Accept': 'application/json',
            **self._opts.headers,
        }
        if self._opts.auth is not None:
            headers.update(_auth_headers(self._opts.auth))

        req_ctx = RequestContext(url=url, method=method, headers=headers, body=body)

        # Request middleware
        for mw in self._middleware:
            if mw.request is not None:
                r = mw.request(req_ctx)
                req_ctx = (await r) if asyncio.iscoroutine(r) else r

        timeout_s = self._opts.timeout_ms / 1000.0
        last_error: Optional[ApiError] = None

        for attempt in range(1, self._opts.max_attempts + 1):
            try:
                status, resp_headers, resp_body = _sync_http(
                    req_ctx.url, req_ctx.method, req_ctx.headers, req_ctx.body, timeout_s,
                )

                res_ctx = ResponseContext(status=status, headers=resp_headers, body=resp_body)
                for mw in self._middleware:
                    if mw.response is not None:
                        r = mw.response(res_ctx)
                        res_ctx = (await r) if asyncio.iscoroutine(r) else r

                if self._cb is not None:
                    self._cb._on_success(res_ctx.body)
                return ok(res_ctx.body)

            except _HttpStatusError as exc:
                if 400 <= exc.status < 500:
                    return err(ApiError(code='HTTP_ERROR', message=str(exc), status=exc.status, body=exc.body))
                last_error = ApiError(code='HTTP_ERROR', message=str(exc), status=exc.status, body=exc.body)
                if self._cb is not None:
                    self._cb._on_failure(exc)

            except (_TimeoutError, asyncio.TimeoutError):
                last_error = ApiError(code='TIMEOUT', message='Request timed out')
                if self._cb is not None:
                    self._cb._on_failure(Exception('timeout'))

            except _NetworkError as exc:
                last_error = ApiError(code='NETWORK_ERROR', message=str(exc))
                if self._cb is not None:
                    self._cb._on_failure(exc)

            except Exception as exc:
                last_error = ApiError(code='UNKNOWN', message=str(exc))
                if self._cb is not None:
                    self._cb._on_failure(exc)

            if attempt < self._opts.max_attempts:
                delay = self._opts.delay_ms * (2 ** (attempt - 1))
                await asyncio.sleep(delay / 1000.0)

        return err(last_error or ApiError(code='UNKNOWN', message='Request failed'))


# ── Factory function ─────────────────────────────────────────────────────

def create_api_client(
    base_url: Optional[str] = None,
    headers: Optional[Dict[str, str]] = None,
    auth: Optional[Auth] = None,
    timeout_ms: float = 30_000,
    max_attempts: int = 3,
    delay_ms: float = 200,
    circuit_breaker: Optional[CircuitBreakerConfig] = None,
) -> ApiClient:
    """Create an ``ApiClient`` with the given configuration."""
    return ApiClient.create(ApiClientOptions(
        base_url=base_url,
        headers=headers or {},
        auth=auth,
        timeout_ms=timeout_ms,
        max_attempts=max_attempts,
        delay_ms=delay_ms,
        circuit_breaker=circuit_breaker,
    ))


__all__ = [
    'ApiClient', 'ApiClientOptions', 'ApiError',
    'Auth', 'AuthProvider', 'BearerAuth', 'BasicAuth', 'ApiKeyAuth',
    'Middleware', 'RequestContext', 'ResponseContext',
    'CircuitBreakerConfig',
    'create_api_client',
    'Ok', 'Err', 'ok', 'err',
]
