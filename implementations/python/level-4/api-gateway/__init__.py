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
import uuid
from collections import deque
from dataclasses import dataclass, field
from typing import (
    Any, Callable, Coroutine, Dict, List, Optional, Protocol, Tuple, TypeVar,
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
    port: int = 8080
    rate_limit_window_ms: float = 60_000
    rate_limit_max: int = 100
    cache_ttl_ms: float = 30_000
    cache_max_size: int = 1000
    cors_origins: List[str] = field(default_factory=lambda: ['*'])
    cors_methods: List[str] = field(default_factory=lambda: ['GET', 'POST', 'PUT', 'DELETE'])
    cors_headers: List[str] = field(default_factory=lambda: ['Content-Type', 'Authorization'])


@dataclass
class Request:
    method: str
    path: str
    headers: Dict[str, str] = field(default_factory=dict)
    body: Any = None
    query: Dict[str, str] = field(default_factory=dict)
    client_id: str = ''

    def __post_init__(self):
        if not self.client_id:
            self.client_id = self.headers.get('x-client-id', 'anonymous')


@dataclass
class Response:
    status: int = 200
    body: Any = None
    headers: Dict[str, str] = field(default_factory=dict)


# ─── Rate limiter (sliding window) ───────────────────────────────────────────

class _RateLimiter:
    def __init__(self, window_ms: float, max_requests: int):
        self._window_ms = window_ms
        self._max = max_requests
        self._clients: Dict[str, deque] = {}

    def allow(self, client_id: str) -> bool:
        now = time.monotonic() * 1000
        window = self._clients.setdefault(client_id, deque())
        cutoff = now - self._window_ms
        while window and window[0] < cutoff:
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
        self._emitter = Emitter()
        self._start_time: Optional[float] = None
        self._request_count = 0
        self._error_count = 0
        self._active_connections = 0

        # Compose L3 primitives
        self._route_table: Dict[str, Dict[str, Callable]] = {}  # method -> {path: handler}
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

    def route(self, method: str, path: str, handler: Callable) -> None:
        method = method.upper()
        if method not in self._route_table:
            self._route_table[method] = {}
        self._route_table[method][path] = handler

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
        start = time.monotonic()
        self._request_count += 1
        self._active_connections += 1

        try:
            self._emitter.emit('request', request)

            # Health endpoint
            if request.path == '/health':
                return Response(status=200, body=self.status())

            # CORS preflight
            if request.method == 'OPTIONS':
                return Response(
                    status=204,
                    headers={
                        'Access-Control-Allow-Origin': ', '.join(self._config.cors_origins),
                        'Access-Control-Allow-Methods': ', '.join(self._config.cors_methods),
                        'Access-Control-Allow-Headers': ', '.join(self._config.cors_headers),
                    },
                )

            # Rate limiting
            if not self._rate_limiter.allow(request.client_id):
                return Response(status=429, body={'error': 'Rate limit exceeded'})

            # Check cache for GET requests
            if request.method == 'GET':
                cache_key = f'{request.method}:{request.path}'
                cached = self._cache.get(cache_key, None)
                if cached is not None:
                    resp = cached
                    resp.headers['X-Cache'] = 'HIT'
                    return resp

            # Route matching
            method_routes = self._route_table.get(request.method, {})

            # Try exact match first, then path-param patterns
            handler = None
            params: Dict[str, str] = {}

            # Build a router for this method's routes
            builder = _router_mod.router()
            for pattern, h in method_routes.items():
                builder = builder.route(pattern, h)
            router = builder.build()
            match_result = router.match(request.path)

            if _is_ok(match_result):
                handler = match_result.value['handler']
                params = match_result.value['params']

            if handler is None:
                return Response(status=404, body={'error': 'Not found'})

            # Build middleware chain
            async def final_handler(req, next_fn):
                result = handler(req, params)
                if asyncio.iscoroutine(result):
                    result = await result
                return result

            chain = Middleware.of(final_handler)
            for mw_fn in reversed(self._middleware_fns):
                chain = Middleware.of(mw_fn).compose(chain)

            result = await chain.run(request)

            if _is_ok(result):
                body = result.value
                if isinstance(body, Response):
                    response = body
                else:
                    response = Response(status=200, body=body)
            else:
                self._error_count += 1
                response = Response(status=500, body={'error': 'Internal server error'})

            # Cache GET responses
            if request.method == 'GET' and response.status == 200:
                cache_key = f'{request.method}:{request.path}'
                resp_copy = Response(
                    status=response.status,
                    body=response.body,
                    headers=dict(response.headers),
                )
                self._cache.set(cache_key, resp_copy)
                response.headers['X-Cache'] = 'MISS'

            # Add CORS headers
            response.headers['Access-Control-Allow-Origin'] = ', '.join(self._config.cors_origins)

            elapsed = (time.monotonic() - start) * 1000
            response.headers['X-Response-Time'] = f'{elapsed:.1f}ms'
            self._emitter.emit('response', {'request': request, 'response': response, 'elapsed_ms': elapsed})

            return response

        except Exception as e:
            self._error_count += 1
            self._emitter.emit('error', e)
            return Response(status=500, body={'error': 'Internal server error'})

        finally:
            self._active_connections -= 1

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
