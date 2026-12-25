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
import time
import importlib.util
from http.client import IncompleteRead
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Protocol, Tuple, Union, runtime_checkable
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request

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

# ── Load L2 fetcher ──────────────────────────────────────────────────────

_fetcher = _load_module(
    'fetcher_l2',
    os.path.join(_ROOT, 'implementations', 'python', 'level-2', 'fetcher', '__init__.py'),
)
open_url = _fetcher.open_url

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
    # What sends a request (added 29 Nov 2026, as TypeScript's `fetch` and Go's http.Client):
    # (url, method, headers, body, timeout_s) -> (status, headers, body), sync or async. A
    # TimeoutError it raises is a timeout; anything else it raises is a network error.
    transport: Optional[Callable[..., Any]] = None

# ── Helpers ──────────────────────────────────────────────────────────────

def _join_url(base: Optional[str], path: str) -> str:
    # One slash at the seam, also for an empty path, as in TypeScript and Go.
    if not base:
        return path
    return f"{base.rstrip('/')}/{path.lstrip('/')}"


def _build_url(url: str, params: Optional[Dict[str, Any]] = None) -> str:
    if not params:
        return url
    # Spaces as %20 and every character but letters, digits and -._~ escaped, as TypeScript and
    # Go now do; True and False as true and false (until 29 Nov 2026: '+', and 'True').
    filtered = {k: (('true' if v else 'false') if isinstance(v, bool) else v) for k, v in params.items() if v is not None}
    return f"{url}?{urlencode(filtered, quote_via=quote, safe='')}" if filtered else url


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

def _read_by(resp: Any, deadline: float) -> bytes:
    """The whole body, or a timeout. The socket's own limit starts again with every byte that comes."""
    parts = []
    while True:
        part = resp.read1(65536)
        if not part:
            left = getattr(resp, 'length', None)
            if left:  # read1 ends quietly when the connection closes early; read does not
                raise IncompleteRead(b''.join(parts), left)
            return b''.join(parts)
        parts.append(part)
        if time.monotonic() > deadline:
            raise _TimeoutError()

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

    deadline = time.monotonic() + timeout_s
    try:
        # Only http and https, and a redirect to another place does not take the credentials along
        # (25 Dec 2026).
        with open_url(req, timeout_s) as resp:
            raw = _read_by(resp, deadline)
            status = resp.status
            resp_headers = dict(resp.headers)
            ct = resp_headers.get('Content-Type', resp_headers.get('content-type', ''))
            try:
                parsed = json.loads(raw.decode('utf-8')) if raw and 'json' in ct else raw.decode('utf-8', errors='replace')
            except (json.JSONDecodeError, UnicodeDecodeError):
                parsed = raw
            return status, resp_headers, parsed
    except HTTPError as exc:
        raw_err = _read_by(exc, deadline) if exc.fp else b''
        ct_err = exc.headers.get('Content-Type', '')
        try:
            body_err = json.loads(raw_err.decode()) if raw_err and 'json' in ct_err else raw_err.decode(errors='replace')
        except Exception:
            body_err = None
        return exc.code, dict(exc.headers), body_err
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
            # Failures in a row count, however far apart, as in TypeScript and Go (until 29 Nov
            # 2026 the breaker's 10 s window forgot older ones).
            cb = CircuitBreaker(CircuitBreakerOptions(
                failure_threshold=o.circuit_breaker.failure_threshold,
                timeout=o.circuit_breaker.reset_time_ms / 1000.0,
                failure_timeout=float('inf'),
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
        transport = self._opts.transport or _sync_http
        attempts = max(1, int(self._opts.max_attempts))

        for attempt in range(1, attempts + 1):
            # The breaker is asked before every try (until 29 Nov 2026 only before the first, so
            # the tries after it reached a service the breaker had just opened on).
            if self._cb is not None and self._cb.get_state() == CircuitBreakerState.OPEN:
                return err(ApiError(code='CIRCUIT_OPEN', message='Circuit breaker is open'))
            answered = False
            try:
                # The default transport blocks, so it runs in a thread (until 29 Nov 2026 it ran on
                # the event loop and held up every other task while it waited).
                if transport is _sync_http:
                    # The limit is over the whole try, its body included. Until 25 Dec 2026 it was only
                    # the socket's, which starts again with every byte: a body that came slowly held
                    # the call for as long as the service liked. The thread ends at its next byte, and
                    # its late answer goes nowhere, also when the caller itself gives up first.
                    status, resp_headers, resp_body = await asyncio.wait_for(asyncio.to_thread(
                        transport, req_ctx.url, req_ctx.method, req_ctx.headers, req_ctx.body, timeout_s), timeout_s)
                else:
                    answer = transport(req_ctx.url, req_ctx.method, req_ctx.headers, req_ctx.body, timeout_s)
                    status, resp_headers, resp_body = (await answer) if asyncio.iscoroutine(answer) else answer
                answered = True
            except _HttpStatusError as exc:
                # A transport may also raise the status instead of returning it.
                status, resp_headers, resp_body = exc.status, {}, exc.body
                answered = True
            except (_TimeoutError, TimeoutError, socket.timeout, asyncio.TimeoutError):
                last_error = ApiError(code='TIMEOUT', message='Request timed out')
                if self._cb is not None:
                    self._cb._on_failure(Exception('timeout'))
            except Exception as exc:
                last_error = ApiError(code='NETWORK_ERROR', message=str(exc))
                if self._cb is not None:
                    self._cb._on_failure(exc)
            if answered:
                # Every answer goes through the response middleware, errors too, as in
                # TypeScript and Go (until 29 Nov 2026 only successes did).
                res_ctx = ResponseContext(status=status, headers=resp_headers, body=resp_body)
                for mw in self._middleware:
                    if mw.response is not None:
                        r = mw.response(res_ctx)
                        res_ctx = (await r) if asyncio.iscoroutine(r) else r
                if res_ctx.status < 500:
                    # The service answered: for the breaker a client error is a success too
                    # (until 29 Nov 2026 a 4xx was neither, so failures before it still counted).
                    if self._cb is not None:
                        self._cb._on_success(res_ctx.body)
                    if res_ctx.status >= 400:
                        return err(ApiError(code='HTTP_ERROR', message=f'HTTP {res_ctx.status}',
                                            status=res_ctx.status, body=res_ctx.body))
                    return ok(res_ctx.body)
                last_error = ApiError(code='HTTP_ERROR', message=f'HTTP {res_ctx.status}',
                                      status=res_ctx.status, body=res_ctx.body)
                if self._cb is not None:
                    self._cb._on_failure(Exception(f'HTTP {res_ctx.status}'))

            if attempt < attempts:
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
    transport: Optional[Callable[..., Any]] = None,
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
        transport=transport,
    ))


__all__ = [
    'ApiClient', 'ApiClientOptions', 'ApiError',
    'Auth', 'AuthProvider', 'BearerAuth', 'BasicAuth', 'ApiKeyAuth',
    'Middleware', 'RequestContext', 'ResponseContext',
    'CircuitBreakerConfig',
    'create_api_client',
    'Ok', 'Err', 'ok', 'err',
]
