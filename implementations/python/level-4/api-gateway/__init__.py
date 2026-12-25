"""
api-gateway — Level 4 Primitive

Async HTTP gateway with routing, middleware, caching, rate limiting,
and graceful shutdown. The "front door" organ.

Composes from L3: router, middleware, cache, monitor, state-machine
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import time
from collections import deque
from dataclasses import KW_ONLY, dataclass, field
from typing import (
    Any, Callable, Dict, List, Optional,
)

# ─── Module loader ────────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_l3 = os.path.normpath(os.path.join(_here, '..', '..', 'level-3'))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# ─── L3 imports ───────────────────────────────────────────────────────────────

_router_mod = _load_module('l4_gw_router', os.path.join(_l3, 'router', '__init__.py'))
RouterBuilder = _router_mod.RouterBuilder
Router = _router_mod.Router

_middleware_mod = _load_module('l4_gw_middleware', os.path.join(_l3, 'middleware', '__init__.py'))
Middleware = _middleware_mod.Middleware

_cache_mod = _load_module('l4_gw_cache', os.path.join(_l3, 'cache', '__init__.py'))
Cache = _cache_mod.Cache

_monitor_mod = _load_module('l4_gw_monitor', os.path.join(_l3, 'monitor', '__init__.py'))
Monitor = _monitor_mod.Monitor

_sm_mod = _load_module('l4_gw_sm', os.path.join(_l3, 'state-machine', '__init__.py'))
state_machine = _sm_mod.state_machine

# ─── L2 imports ───────────────────────────────────────────────────────────────

_emitter_mod = _load_module('l4_gw_emitter', os.path.join(_l2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter

_result_mod = _load_module('l4_gw_result', os.path.join(_l2, 'result', '__init__.py'))
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err


def _is_ok(x: Any) -> bool:
    """Duck-type check for Ok across module boundaries."""
    return type(x).__name__ == 'Ok'


def _is_err(x: Any) -> bool:
    """Duck-type check for Err across module boundaries."""
    return type(x).__name__ == 'Err'

# ─── Data types ───────────────────────────────────────────────────────────────

@dataclass
class GatewayConfig:
    _: KW_ONLY  # port stood here until 25 Dec 2026 and nothing read it: what follows is given by name
    rate_limit_window_ms: float = 60_000
    rate_limit_max: int = 100
    cache_ttl_ms: float = 30_000
    cache_max_size: int = 1000
    cors_origins: List[str] = field(default_factory=lambda: ['*'])
    cors_methods: List[str] = field(default_factory=lambda: ['GET', 'POST', 'PUT', 'DELETE'])
    cors_headers: List[str] = field(default_factory=lambda: ['Content-Type', 'Authorization'])
    # The clock, in seconds (added 29 Nov 2026).
    now: Optional[Callable[[], float]] = None
    # Which request headers tell one caller's cached answer from another's. None, the default, is
    # every header: whatever header carries the credential, two callers never share an answer. A list
    # narrows it to those headers (Authorization and Cookie are always among them), for more cache
    # hits when the host knows where its credentials travel (added 6 Dec 2026).
    cache_vary_headers: Optional[List[str]] = None


@dataclass
class Request:
    method: str
    path: str
    headers: Dict[str, str] = field(default_factory=dict)
    body: Any = None
    query: Dict[str, str] = field(default_factory=dict)
    client_id: str = ''
    # Attached by the auth-system's middleware.
    session: Any = None

    def __post_init__(self):
        # Who is asking, for the rate limit, is what the host program says (the connection's address,
        # or the user it has authenticated), never what the request says about itself: until
        # 30 Nov 2026 an `x-client-id` header was believed, so a caller chose its own bucket and
        # had no limit. Callers the host does not name share one bucket.
        if not self.client_id:
            self.client_id = 'anonymous'


@dataclass
class Response:
    status: int = 200
    body: Any = None
    headers: Dict[str, str] = field(default_factory=dict)


def _as_response(value: Any) -> Response:
    """What a middleware answered. A dict with a status and a body (and headers) is that answer: until
    25 Dec 2026 a middleware's `{'status': 401, 'body': ...}` went out as a 200 with the dict in it."""
    if isinstance(value, Response):
        return value
    if (isinstance(value, dict) and type(value.get('status')) is int and 'body' in value
            and set(value) <= {'status', 'headers', 'body'}):
        return Response(status=value['status'], body=value['body'], headers=dict(value.get('headers') or {}))
    return Response(status=200, body=value)


# ─── Rate limiter (sliding window) ───────────────────────────────────────────

class _RateLimiter:
    def __init__(self, window_ms: float, max_requests: int):
        self._window_ms = window_ms
        self._max = max_requests
        self._clients: Dict[str, deque] = {}
        self._checks = 0

    def allow(self, client_id: str, now: float) -> bool:
        # A request counts while now < its time + the window (until 29 Nov 2026 one exactly a
        # window old still counted).
        # Every 1024 checks, the clients with nothing left in the window are dropped: they count as new ones anyway. Until 29 Nov 2026 a client was kept for ever once seen, so a stream of new clients (new addresses, or new x-client-id values where that header is read) grew it without end.
        self._checks += 1
        if self._checks % 1024 == 0:
            for cid in [c for c, w in self._clients.items() if not w or now >= w[-1] + self._window_ms]:
                del self._clients[cid]
        window = self._clients.setdefault(client_id, deque())
        while window and now >= window[0] + self._window_ms:
            window.popleft()
        if len(window) >= self._max:
            return False
        window.append(now)
        return True


# ─── Gateway ──────────────────────────────────────────────────────────────────

class Gateway:
    """
    Async HTTP gateway composing router, middleware, cache, monitor,
    and state-machine for lifecycle management.

    Usage:
        gw = api_gateway(GatewayConfig())
        gw.route('GET', '/users', handler)
        gw.use(logging_middleware)
        async with gw:
            response = await gw.handle(request)
    """

    def __init__(self, config: GatewayConfig):
        self._config = config
        self._clock: Callable[[], float] = config.now or time.monotonic
        self._emitter = Emitter()
        self._start_time: Optional[float] = None
        self._request_count = 0
        self._error_count = 0
        self._active_connections = 0

        # Compose L3 primitives
        self._route_table: Dict[str, Dict[str, Any]] = {}  # method -> {path: (handler, before)}
        self._routers: Dict[str, Any] = {}  # method -> its routes compiled, until a route is added
        self._middleware_fns: List[Callable] = []
        self._cache = Cache(max_size=config.cache_max_size, ttl_ms=config.cache_ttl_ms)
        self._rate_limiter = _RateLimiter(config.rate_limit_window_ms, config.rate_limit_max)

        # State machine for lifecycle
        self._sm = state_machine(
            initial='stopped',
            states={
                'stopped': {'on': {'START': 'starting'}},
                'starting': {'on': {'READY': 'running'}},
                'running': {'on': {'DRAIN': 'draining', 'STOP': 'stopped'}},
                'draining': {'on': {'DRAINED': 'stopped'}},
            },
        )

    # ── Context manager ──────────────────────────────────────────────────────

    async def __aenter__(self) -> 'Gateway':
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.stop()

    # ── Route & middleware registration ───────────────────────────────────────

    def route(self, method: str, path: str, handler: Callable, before: Optional[Callable] = None) -> None:
        """Register a route. `before(request, params)`, plain or async, is asked on every request for
        it, a cached one too: a Response it gives is the answer, None lets the request go on. A check
        made in the handler is not made for an answer from the cache (added 25 Dec 2026)."""
        method = method.upper()
        if method not in self._route_table:
            self._route_table[method] = {}
        self._route_table[method][path] = (handler, before)
        self._routers.pop(method, None)

    def use(self, middleware_fn: Callable) -> None:
        self._middleware_fns.append(middleware_fn)

    # ── Lifecycle ─────────────────────────────────────────────────────────────

    async def start(self) -> None:
        self._sm.send('START')
        self._start_time = time.monotonic()
        self._sm.send('READY')
        self._emitter.emit('start', {})

    async def stop(self) -> None:
        if self._sm.state() == 'running':
            self._sm.send('DRAIN')
            # Wait for active connections to drain (with timeout)
            deadline = time.monotonic() + 5.0
            while self._active_connections > 0 and time.monotonic() < deadline:
                await asyncio.sleep(0.01)
            self._sm.send('DRAINED')
            self._emitter.emit('stop', {})

    def status(self) -> Dict[str, Any]:
        uptime = (time.monotonic() - self._start_time) if self._start_time else 0
        return {
            'state': self._sm.state(),
            'uptime': uptime,
            'requests': self._request_count,
            'errors': self._error_count,
            'activeConnections': self._active_connections,
        }

    # ── Request handling ──────────────────────────────────────────────────────

    async def handle(self, request: Request) -> Response:
        """Answer one request, in this order (the Lean model of the api-gateway section of
        proofs/lean/Uncode/Level4.lean): not running, 503; /health; the CORS preflight; the
        middleware (auth goes there); the client's sliding window, 429; a fresh cached answer for
        the same method, URL and credentials; no route, 404; the handler: a failure is a 500 with a
        fixed message and is not cached, a 2xx GET answer is cached.

        Until 29 Nov 2026 the rate limit and the cache came before the middleware, and the cache key
        was the method and path only: Bob got Alice's cached page, and a request with no
        credentials got it too, past the auth middleware. A stopped gateway still answered."""
        start = self._clock()
        self._request_count += 1
        self._active_connections += 1
        try:
            self._emitter.emit('request', request)

            if self._sm.state() != 'running':
                return Response(status=503, body={'error': 'Service unavailable'})

            if request.path == '/health':
                return Response(status=200, body=self.status())

            if request.method == 'OPTIONS':
                return Response(status=204, headers=self._cors_headers(request, preflight=True))

            # The rate limit comes before the middleware, where the credentials are checked, and a
            # refused request counts in its client's window (decided 6 Dec 2026, Lean:
            # gateway_refused_logins_are_limited). From 29 Nov to then it came after, so a client
            # could try credentials at any rate; before 29 Nov the cache came before auth as well.
            if not self._rate_limiter.allow(request.client_id, self._clock() * 1000):
                response = Response(status=429, body={'error': 'Rate limit exceeded'})
                response.headers.update(self._cors_headers(request, preflight=False))
                return response

            async def terminal(req: Request, next_fn: Callable) -> Response:
                return await self._serve(req)

            chain = Middleware.of(terminal)
            for mw_fn in reversed(self._middleware_fns):
                chain = Middleware.of(mw_fn).compose(chain)
            result = await chain.run(request)
            if _is_ok(result):
                response = _as_response(result.value)
            else:
                self._error_count += 1
                response = Response(status=500, body={'error': 'Internal server error'})

            response.headers.update(self._cors_headers(request, preflight=False))
            elapsed = (self._clock() - start) * 1000
            response.headers['X-Response-Time'] = f'{elapsed:.1f}ms'
            self._emitter.emit('response', {'request': request, 'response': response, 'elapsed_ms': elapsed})
            return response

        except Exception as e:
            self._error_count += 1
            self._emitter.emit('error', e)
            return Response(status=500, body={'error': 'Internal server error'})
        finally:
            self._active_connections -= 1

    async def _serve(self, request: Request) -> Response:
        cache_key = None
        if request.method == 'GET':
            # The full URL and whatever identifies the caller, so one user's answer never goes to
            # another. Until 6 Dec 2026 only the Authorization and Cookie headers counted (and only in
            # two spellings), so a caller identified by an X-API-Key header, or by AUTHORIZATION,
            # was served the first caller's answer; and the query was joined with "&" and "=", so
            # {a: "1&b=2"} and {a: "1", b: "2"} shared a key.
            cache_key = (request.method, request.path, tuple(sorted(request.query.items())), self._caller_key(request))

        # Compiled once, as a cached answer is routed too (its route's `before` is asked).
        routes = self._routers.get(request.method)
        if routes is None:
            builder = _router_mod.router()
            for pattern, h in self._route_table.get(request.method, {}).items():
                builder = builder.route(pattern, h)
            routes = builder.build()
            if request.method in self._route_table:  # not one for every method a caller makes up
                self._routers[request.method] = routes
        match_result = routes.match(request.path)
        if not _is_ok(match_result):
            return Response(status=404, body={'error': 'Not found'})
        handler, before = match_result.value['handler']
        params = match_result.value['params']

        try:
            if before is not None:
                refused = before(request, params)
                if asyncio.iscoroutine(refused):
                    refused = await refused
                if refused is not None:
                    return refused
            cached = self._cache.get(cache_key, None) if cache_key is not None else None
            if cached is not None:
                return Response(status=cached.status, body=cached.body, headers={**cached.headers, 'X-Cache': 'HIT'})
            result = handler(request, params)
            if asyncio.iscoroutine(result):
                result = await result
        except Exception as e:
            self._error_count += 1
            self._emitter.emit('error', e)
            return Response(status=500, body={'error': 'Internal server error'})
        response = result if isinstance(result, Response) else Response(status=200, body=result)

        # An answer that sets a cookie is one caller's own and is never stored (6 Dec 2026).
        sets_cookie = any(k.lower() == 'set-cookie' for k in response.headers)
        if cache_key is not None and 200 <= response.status < 300 and not sets_cookie:
            self._cache.set(cache_key, Response(status=response.status, body=response.body, headers=dict(response.headers)))
            response.headers['X-Cache'] = 'MISS'
        return response

    def _caller_key(self, request: Request) -> tuple:
        """The request headers that tell callers apart, names in lower case, in order."""
        vary = self._config.cache_vary_headers
        wanted = None if vary is None else {h.lower() for h in vary} | {'authorization', 'cookie'}
        return tuple(sorted((k.lower(), str(v)) for k, v in request.headers.items()
                            if wanted is None or k.lower() in wanted))

    def _cors_headers(self, request: Request, preflight: bool) -> Dict[str, str]:
        """One origin, the request's, when it is allowed, or '*' (until 29 Nov 2026 every allowed
        origin was joined into one header, which no browser accepts)."""
        origins = self._config.cors_origins
        origin = request.headers.get('Origin', request.headers.get('origin', ''))
        if '*' in origins:
            out = {'Access-Control-Allow-Origin': '*'}
        elif origin in origins:
            out = {'Access-Control-Allow-Origin': origin, 'Vary': 'Origin'}
        else:
            return {}
        if preflight:
            out['Access-Control-Allow-Methods'] = ', '.join(self._config.cors_methods)
            out['Access-Control-Allow-Headers'] = ', '.join(self._config.cors_headers)
        return out

    def on(self, event: str, fn: Callable) -> Callable:
        return self._emitter.on(event, fn)


# ─── Factory ──────────────────────────────────────────────────────────────────

def api_gateway(config: Optional[GatewayConfig] = None) -> Gateway:
    """Create an API gateway instance."""
    return Gateway(config or GatewayConfig())


__all__ = [
    'api_gateway',
    'Gateway',
    'GatewayConfig',
    'Request',
    'Response',
]
