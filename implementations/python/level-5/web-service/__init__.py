"""
web-service -- Level 5 Organism

A complete web application composing all Level 4 organs into a cohesive
service with lifecycle management. Zero new primitives -- pure composition.

Composes from L4: api-gateway, auth-system, data-pipeline, event-bus,
                  task-engine, notification-system
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
import time
from dataclasses import KW_ONLY, dataclass, field
from typing import Any, Callable, Dict, List, Optional


# -- Module loader -----------------------------------------------------------

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_here = os.path.dirname(os.path.abspath(__file__))
_l4 = os.path.normpath(os.path.join(_here, '..', '..', 'level-4'))

# -- L4 imports --------------------------------------------------------------

_gw_mod = _load_module('l5_ws_gw', os.path.join(_l4, 'api-gateway', '__init__.py'))
Gateway = _gw_mod.Gateway
GatewayConfig = _gw_mod.GatewayConfig
Request = _gw_mod.Request
Response = _gw_mod.Response
api_gateway = _gw_mod.api_gateway

_auth_mod = _load_module('l5_ws_auth', os.path.join(_l4, 'auth-system', '__init__.py'))
AuthSystem = _auth_mod.AuthSystem
AuthConfig = _auth_mod.AuthConfig
auth_system = _auth_mod.auth_system

_dp_mod = _load_module('l5_ws_dp', os.path.join(_l4, 'data-pipeline', '__init__.py'))
DataPipeline = _dp_mod.DataPipeline
DataPipelineConfig = _dp_mod.DataPipelineConfig
data_pipeline = _dp_mod.data_pipeline

_eb_mod = _load_module('l5_ws_eb', os.path.join(_l4, 'event-bus', '__init__.py'))
EventBus = _eb_mod.EventBus
EventBusOptions = _eb_mod.EventBusOptions
event_bus = _eb_mod.event_bus
_settled = _eb_mod.settled  # an async operation ends with its plain listeners told (30 Nov 2026)

_te_mod = _load_module('l5_ws_te', os.path.join(_l4, 'task-engine', '__init__.py'))
TaskEngine = _te_mod.TaskEngine
TaskEngineConfig = _te_mod.TaskEngineConfig
task_engine = _te_mod.task_engine
Step = _te_mod.Step

_ns_mod = _load_module('l5_ws_ns', os.path.join(_l4, 'notification-system', '__init__.py'))
NotificationSystem = _ns_mod.NotificationSystem
NotificationConfig = _ns_mod.NotificationConfig
notification_system = _ns_mod.notification_system


def _is_ok(x: Any) -> bool:
    return type(x).__name__ == 'Ok'


def _is_err(x: Any) -> bool:
    return type(x).__name__ == 'Err'


# -- Config ------------------------------------------------------------------

@dataclass
class RouteConfig:
    method: str
    path: str
    handler: Callable
    auth_required: bool = False
    auth_action: Optional[str] = None


@dataclass
class WebServiceConfig:
    name: str = 'web-service'
    _: KW_ONLY  # port stood here until 25 Dec 2026 and nothing read it: what follows is given by name
    routes: List[RouteConfig] = field(default_factory=list)
    auth: Optional[AuthConfig] = None
    gateway: Optional[GatewayConfig] = None
    pipeline: Optional[DataPipelineConfig] = None
    task_engine: Optional[TaskEngineConfig] = None
    notifications: Optional[NotificationConfig] = None
    event_bus_options: Optional[EventBusOptions] = None
    # More parts to start after the built-in ones, in order (added 29 Nov 2026): each has a
    # `name`, `start()` and `stop()` (plain or async) and may have `healthy()`.
    organs: List[Any] = field(default_factory=list)


class ServiceStartError(Exception):
    """A part failed to start; the parts started before it were stopped again."""

    def __init__(self, organ: str, cause: Exception):
        super().__init__(f'{organ} failed to start: {cause}')
        self.organ = organ
        self.cause = cause


class ServiceStopError(Exception):
    """Parts that failed to stop; every other part was stopped."""

    def __init__(self, failures: List[Any]):
        super().__init__('failed to stop: ' + ', '.join(f'{n} ({e})' for n, e in failures))
        self.failures = failures


async def _call(fn: Callable) -> Any:
    result = fn()
    if asyncio.iscoroutine(result):
        result = await result
    return result


# -- Health ------------------------------------------------------------------

@dataclass
class OrganHealth:
    name: str
    healthy: bool
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass
class HealthReport:
    status: str  # 'healthy', 'degraded', 'stopped'
    organs: List[OrganHealth] = field(default_factory=list)
    uptime: float = 0.0


# -- Web Service -------------------------------------------------------------

class WebService:
    """
    Level 5 organism: a complete web application composing all L4 organs.

    Usage:
        config = WebServiceConfig(name='my-app')
        async with WebService(config) as svc:
            response = await svc.handle(request)
    """

    def __init__(self, config: Optional[WebServiceConfig] = None):
        self._config = config or WebServiceConfig()
        self._start_time: Optional[float] = None
        self._running = False
        self._started: List[Any] = []

        # -- Compose organs --
        # 1. Event bus (nervous system -- started first)
        self._event_bus = event_bus(
            self._config.event_bus_options or EventBusOptions(persistent=True),
        )

        # 2. Auth system
        self._auth = auth_system(self._config.auth or AuthConfig())

        # 3. API gateway (front door)
        gw_cfg = self._config.gateway or GatewayConfig()
        self._gateway = api_gateway(gw_cfg)

        # 4. Data pipeline (background processing)
        self._pipeline: Optional[DataPipeline] = None
        if self._config.pipeline:
            self._pipeline = data_pipeline(self._config.pipeline)

        # 5. Task engine (workflow orchestration)
        self._task_engine = task_engine(
            self._config.task_engine or TaskEngineConfig(),
        )

        # 6. Notification system
        self._notifications = notification_system(
            self._config.notifications or NotificationConfig(),
        )

        # -- Wire auth middleware into gateway --
        self._auth_actions: Dict[str, Optional[str]] = {}
        self._register_routes()

    # -- Context manager -----------------------------------------------------

    async def __aenter__(self) -> 'WebService':
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.stop()

    # -- Lifecycle -----------------------------------------------------------

    def _organs(self) -> List[Any]:
        """The parts, in start order: the built-in ones, then the ones given in the config."""
        parts: List[Any] = []

        class _Part:
            def __init__(self, name, start, stop, healthy):
                self.name, self.start, self.stop, self.healthy = name, start, stop, healthy
        parts.append(_Part('api-gateway', lambda: self._gateway.start(), lambda: self._gateway.stop(),
                           lambda: self._gateway.status().get('state') == 'running'))
        if self._pipeline:
            parts.append(_Part('data-pipeline', lambda: self._pipeline.start(), lambda: self._pipeline.stop(), lambda: True))
        return parts + list(self._config.organs)

    @_settled
    async def start(self) -> None:
        """Start the parts in order (event-bus -> auth -> gateway -> pipeline -> the config's parts).

        If a part fails to start, the parts started before it are stopped again, last first, and
        ServiceStartError is raised: the service is not running (rules proved in Lean, Level5.lean,
        `ws_*`). Until 29 Nov 2026 the service counted as running before any part had started, and a
        part that failed left the ones before it running.
        """
        if self._running:
            return
        self._event_bus.publish('service.starting', {'name': self._config.name})
        self._started: List[Any] = []
        for organ in self._organs():
            try:
                await _call(organ.start)
            except Exception as e:
                for done in reversed(self._started):
                    try:
                        await _call(done.stop)
                    except Exception:
                        pass
                self._started = []
                self._event_bus.publish('service.failed', {'name': self._config.name, 'organ': organ.name})
                raise ServiceStartError(organ.name, e) from e
            self._started.append(organ)
        self._start_time = time.monotonic()
        self._running = True
        self._event_bus.publish('service.started', {'name': self._config.name})

    @_settled
    async def stop(self) -> None:
        """Stop every started part in reverse order (graceful drain), even when one fails to stop;
        then raise ServiceStopError naming those that failed. Until 29 Nov 2026 a part that failed to
        stop left the parts before it running."""
        if not self._running:
            return
        self._event_bus.publish('service.stopping', {'name': self._config.name})
        failures = []
        for organ in reversed(self._started):
            try:
                await _call(organ.stop)
            except Exception as e:
                failures.append((organ.name, e))
        self._started = []
        self._running = False
        self._event_bus.publish('service.stopped', {'name': self._config.name})
        if failures:
            raise ServiceStopError(failures)

    def status(self) -> Dict[str, Any]:
        """Current service status."""
        uptime = (time.monotonic() - self._start_time) if self._start_time else 0
        return {
            'name': self._config.name,
            'running': self._running,
            'uptime': uptime,
            'gateway': self._gateway.status(),
            'pipeline': self._pipeline.status() if self._pipeline else None,
        }

    def health(self) -> HealthReport:
        """Per-organ health: 'stopped' while the service is not running, 'healthy' while every part
        is well, else 'degraded'. Until 29 Nov 2026 only the gateway was asked, the parts were always
        well, and a stopped service was 'degraded'."""
        organs: List[OrganHealth] = [OrganHealth(name='auth-system', healthy=True),
                                     OrganHealth(name='event-bus', healthy=True)]
        for organ in (self._started if self._running else self._organs()):
            check = getattr(organ, 'healthy', None)
            try:
                well = bool(check()) if callable(check) else True
            except Exception:
                well = False
            details = self._gateway.status() if organ.name == 'api-gateway' else (
                self._pipeline.status() if organ.name == 'data-pipeline' and self._pipeline else {})
            organs.append(OrganHealth(name=organ.name, healthy=well and self._running, details=details))
        organs.append(OrganHealth(name='task-engine', healthy=True))
        organs.append(OrganHealth(name='notification-system', healthy=True))
        if not self._running:
            overall = 'stopped'
        elif all(o.healthy for o in organs):
            overall = 'healthy'
        else:
            overall = 'degraded'
        uptime = (time.monotonic() - self._start_time) if self._start_time else 0
        return HealthReport(status=overall, organs=organs, uptime=uptime)

    # -- Request handling ----------------------------------------------------

    @_settled
    async def handle(self, request: Request) -> Response:
        """Handle an HTTP request through the full organ chain."""
        self._event_bus.publish('request.received', {
            'method': request.method,
            'path': request.path,
        })

        # x-user-id is this service's word on who asks, so one the request brought itself is dropped
        # (until 25 Dec 2026 a handler on a public route read the caller's own).
        request.headers = {k: v for k, v in request.headers.items() if k.lower() != 'x-user-id'}
        response = await self._gateway.handle(request)

        self._event_bus.publish('request.completed', {
            'method': request.method,
            'path': request.path,
            'status': response.status,
        })

        return response

    # -- Organ accessors (for direct composition) ----------------------------

    @property
    def gateway(self) -> Gateway:
        return self._gateway

    @property
    def auth(self) -> AuthSystem:
        return self._auth

    @property
    def bus(self) -> EventBus:
        return self._event_bus

    @property
    def engine(self) -> TaskEngine:
        return self._task_engine

    @property
    def notifications(self) -> NotificationSystem:
        return self._notifications

    @property
    def pipeline(self) -> Optional[DataPipeline]:
        return self._pipeline

    # -- Route registration --------------------------------------------------

    def route(self, method: str, path: str, handler: Callable,
              auth_required: bool = False, auth_action: Optional[str] = None) -> None:
        """Register a route dynamically."""
        route_key = f'{method.upper()}:{path}'
        self._auth_actions[route_key] = auth_action if auth_required else None

        async def check(req: Request, params: dict) -> Optional[Response]:
            # Extract token from Authorization header
            auth_header = req.headers.get('Authorization', req.headers.get('authorization', ''))
            if not auth_header.startswith('Bearer '):
                return Response(status=401, body={'error': 'Missing or invalid token'})

            session = self._auth.session(auth_header[7:])
            if session is None:
                return Response(status=401, body={'error': 'Invalid or expired token'})

            # Check authorization if action specified
            if auth_action and _is_err(await self._auth.authorize(session, auth_action)):
                return Response(status=403, body={'error': 'Forbidden'})

            req.headers['x-user-id'] = session.user_id
            return None

        # Asked before the cache. Until 25 Dec 2026 the check was made in the handler, so a revoked or
        # expired session went on reading its cached pages for as long as the cache kept them (30 s).
        self._gateway.route(method, path, handler, before=check if auth_required else None)

    def _register_routes(self) -> None:
        """Register routes from config."""
        for rc in self._config.routes:
            self.route(rc.method, rc.path, rc.handler,
                       rc.auth_required, rc.auth_action)

    # -- Workflow helpers ----------------------------------------------------

    def define_workflow(self, name: str, steps: list) -> None:
        """Register a workflow on the task engine."""
        self._task_engine.define(name, steps)

    @_settled
    async def run_workflow(self, name: str, input_data: Any = None):
        """Run a workflow and publish events about it."""
        self._event_bus.publish('workflow.started', {'name': name})
        result = await self._task_engine.run(name, input_data)
        if _is_ok(result):
            self._event_bus.publish('workflow.completed', {
                'name': name,
                'output': result.value,
            })
        else:
            self._event_bus.publish('workflow.failed', {
                'name': name,
                'error': str(result.error),
            })
        return result

    def on(self, event: str, fn: Callable) -> Callable:
        """Subscribe to service-level events via the event bus."""
        return self._event_bus.subscribe(event, fn)


# -- Factory -----------------------------------------------------------------

def web_service(config: Optional[WebServiceConfig] = None) -> WebService:
    """Create a web service instance."""
    return WebService(config)


__all__ = [
    'web_service',
    'WebService',
    'WebServiceConfig',
    'ServiceStartError',
    'ServiceStopError',
    'RouteConfig',
    'HealthReport',
    'OrganHealth',
]
