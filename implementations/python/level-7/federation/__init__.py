"""
federation -- Level 7 Primitive

Multi-factory coordinator. Manages a pool of L6 factories, routes
build requests to the best-fit factory, cascades updates across all
member factories, and tracks cross-factory dependencies.

Composes from L6: factory (multiple instances — the pool)
Composes from L5: agent (routing intelligence)
Composes from L4: event-bus (cross-factory events),
                  task-engine (coordinated build DAGs)
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import importlib.util
import os
import sys
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

_beside: set = set()  # async listeners that run now: the event loop itself holds a task only weakly


def _run_beside(event: str, out: Any) -> None:
    """What an async listener gave back runs on the event loop, beside the call that emitted, and its
    error is logged like any listener's, as in the emitter (level 2). Until 25 Dec 2026 it never ran."""
    log = logging.getLogger(__name__)

    async def run() -> None:
        try:
            await out
        except Exception as exc:
            log.warning("Error in event listener for '%s': %s", event, exc)

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        if inspect.iscoroutine(out):
            out.close()
        log.warning("Async listener for '%s' did not run: no event loop is running", event)
        return
    task = loop.create_task(run())
    _beside.add(task)
    task.add_done_callback(_beside.discard)


# -- Module loader -----------------------------------------------------------

def _load_module(name: str, path: str) -> Any:
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


_here = os.path.dirname(os.path.abspath(__file__))
_l6 = os.path.normpath(os.path.join(_here, '..', '..', 'level-6'))
_l5 = os.path.normpath(os.path.join(_here, '..', '..', 'level-5'))
_l4 = os.path.normpath(os.path.join(_here, '..', '..', 'level-4'))

# -- L6 imports --------------------------------------------------------------

_factory_mod = _load_module('l7_fed_factory', os.path.join(_l6, 'factory', '__init__.py'))
L6Factory = _factory_mod.Factory
FactoryConfig = _factory_mod.FactoryConfig


# -- Types -------------------------------------------------------------------

class FactoryHealth(Enum):
    HEALTHY = 'healthy'
    DEGRADED = 'degraded'
    OFFLINE = 'offline'


@dataclass
class FactoryCapabilities:
    languages: List[str] = field(default_factory=list)
    levels: List[int] = field(default_factory=list)
    domain: Optional[str] = None
    max_concurrency: int = 4


@dataclass
class FactoryEntry:
    name: str
    factory: Any  # L6Factory
    capabilities: FactoryCapabilities
    health: FactoryHealth = FactoryHealth.HEALTHY
    build_count: int = 0
    last_active: float = 0.0


@dataclass
class RouteRequest:
    lang: str
    level: int
    primitive: str
    domain: Optional[str] = None


@dataclass
class RouteResult:
    ok: bool
    factory_name: str
    lang: str
    level: int
    primitive: str
    output: Any = None
    error: Optional[str] = None


@dataclass
class BroadcastUpdate:
    type: str  # 'primitive-update', 'config-change', 'health-check'
    payload: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BroadcastResult:
    factory: str
    applied: bool
    error: Optional[str] = None


@dataclass
class FederationStatus:
    factories: int = 0
    healthy: int = 0
    degraded: int = 0
    offline: int = 0
    total_builds: int = 0


@dataclass
class FederationConfig:
    routing_strategy: str = 'capability'  # 'capability', 'load', 'domain'
    max_factories: int = 100


# -- Federation --------------------------------------------------------------

class Federation:
    """
    Level 7 multi-factory coordinator. Manages a pool of L6 factories,
    routes build requests, and cascades updates.

    Usage::

        fed = Federation()
        fed.add_factory('ts-main', factory_instance, capabilities)
        result = await fed.route(RouteRequest(lang='typescript', level=0, primitive='identity'))
    """

    def __init__(self, config: Optional[FederationConfig] = None):
        self._config = config or FederationConfig()
        self._pool: Dict[str, FactoryEntry] = {}
        self._handlers: Dict[str, List[Callable]] = {}

    # -- Async context manager -----------------------------------------------

    async def __aenter__(self) -> 'Federation':
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        self._pool.clear()

    # -- Event emission ------------------------------------------------------

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        # A listener that fails does not stop the others or the call that emitted, as in the emitter
        # (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make
        # the next one skipped. Until 29 Nov 2026 the error came out of the call, after its work was done.
        for fn in list(self._handlers.get(event, [])):
            try:
                out = fn(data)
                if inspect.isawaitable(out):
                    _run_beside(event, out)
            except Exception as exc:
                logging.getLogger(__name__).warning("Error in event listener for '%s': %s", event, exc)

    # -- Factory management --------------------------------------------------

    # The rules proved in Lean (Level7.lean, `federation_*`). Until 29 Nov 2026: a second factory of
    # the same name replaced the first, one with no language got in, and the pool had no limit;
    # under 'load' a factory with ten builds or more scored 0 or less and was never chosen, even
    # when it was the only one that could build; 'domain' boosted nothing more than 'capability';
    # there was no factories() or destroy().

    def add_factory(
        self, name: str, factory_instance: Any,
        capabilities: FactoryCapabilities,
    ) -> None:
        if not name or not name.strip():
            raise ValueError('Factory name must not be empty')
        if name in self._pool:
            raise ValueError(f'Factory {name!r} already exists')
        if not capabilities.languages:
            raise ValueError('Factory must declare at least one language')
        if len(self._pool) >= self._config.max_factories:
            raise ValueError(f'Pool is full (max {self._config.max_factories} factories)')
        if not hasattr(factory_instance, 'build_one'):
            raise TypeError('Factory must have a build_one method')
        if not hasattr(factory_instance, 'status'):
            raise TypeError('Factory must have a status method')

        self._pool[name] = FactoryEntry(
            name=name,
            factory=factory_instance,
            capabilities=FactoryCapabilities(
                languages=list(capabilities.languages), levels=list(capabilities.levels),
                domain=capabilities.domain, max_concurrency=capabilities.max_concurrency),
            last_active=time.monotonic(),
        )
        self._emit('factory:added', {'name': name})

    def remove_factory(self, name: str) -> bool:
        if name in self._pool:
            del self._pool[name]
            self._emit('factory:removed', {'name': name})
            return True
        return False

    def factories(self) -> List[str]:
        """The names of the factories, in the order they were added."""
        return list(self._pool.keys())

    factory_names = factories

    def destroy(self) -> None:
        """Empty the pool and drop every event handler."""
        self._pool.clear()
        self._handlers.clear()

    # -- Routing -------------------------------------------------------------

    def _eligible(self, entry: FactoryEntry, request: RouteRequest) -> bool:
        return entry.health != FactoryHealth.OFFLINE and request.lang in entry.capabilities.languages

    def _score_factory(self, entry: FactoryEntry, request: RouteRequest) -> int:
        """10 for the language, 10 for the level, 20 for the domain (40 under 'domain'), 5 less when
        degraded, and under 'load' less by the builds already routed to it."""
        score = 10
        if request.level in entry.capabilities.levels:
            score += 10
        if request.domain and entry.capabilities.domain == request.domain:
            score += 40 if self._config.routing_strategy == 'domain' else 20
        if entry.health == FactoryHealth.DEGRADED:
            score -= 5
        if self._config.routing_strategy == 'load':
            score -= entry.build_count
        return score

    def _select_factory(self, request: RouteRequest) -> Optional[FactoryEntry]:
        """The first eligible factory with the best score; None when none is eligible."""
        best = None
        for entry in self._pool.values():
            if self._eligible(entry, request) and (best is None or self._score_factory(entry, request) > self._score_factory(best, request)):
                best = entry
        return best

    async def route(self, request: RouteRequest) -> RouteResult:
        entry = self._select_factory(request)
        if entry is None:
            error = f'No factory for {request.lang}/L{request.level}/{request.primitive}'
            self._emit('request:failed', {
                'factory': 'none', 'error': error,
            })
            return RouteResult(
                ok=False, factory_name='none',
                lang=request.lang, level=request.level,
                primitive=request.primitive, error=error,
            )

        self._emit('request:routed', {'factory': entry.name})
        entry.build_count += 1
        entry.last_active = time.monotonic()

        try:
            result = await entry.factory.build_one(request.primitive)
            ok = result.success
            self._emit('request:completed', {
                'factory': entry.name, 'ok': ok,
            })
            return RouteResult(
                ok=ok, factory_name=entry.name,
                lang=request.lang, level=request.level,
                primitive=request.primitive,
                output=result.output,
                error=result.error,
            )
        except Exception as e:
            error = str(e)
            self._emit('request:failed', {
                'factory': entry.name, 'error': error,
            })
            return RouteResult(
                ok=False, factory_name=entry.name,
                lang=request.lang, level=request.level,
                primitive=request.primitive, error=error,
            )

    # -- Broadcast -----------------------------------------------------------

    async def broadcast(self, update: BroadcastUpdate) -> List[BroadcastResult]:
        self._emit('broadcast:sent', {'type': update.type, 'targets': len(self._pool)})

        async def _apply(name: str, entry: FactoryEntry) -> BroadcastResult:
            try:
                if update.type == 'health-check':
                    entry.factory.status()
                    entry.health = FactoryHealth.HEALTHY
                self._emit('broadcast:applied', {'factory': name, 'type': update.type})
                return BroadcastResult(factory=name, applied=True)
            except Exception as e:
                entry.health = FactoryHealth.DEGRADED
                return BroadcastResult(factory=name, applied=False, error=str(e))

        results = await asyncio.gather(
            *(_apply(name, entry) for name, entry in self._pool.items())
        )
        return list(results)

    # -- Status --------------------------------------------------------------

    def status(self) -> FederationStatus:
        healthy = sum(1 for e in self._pool.values() if e.health == FactoryHealth.HEALTHY)
        degraded = sum(1 for e in self._pool.values() if e.health == FactoryHealth.DEGRADED)
        offline = sum(1 for e in self._pool.values() if e.health == FactoryHealth.OFFLINE)
        total_builds = sum(e.build_count for e in self._pool.values())

        return FederationStatus(
            factories=len(self._pool),
            healthy=healthy,
            degraded=degraded,
            offline=offline,
            total_builds=total_builds,
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable) -> Callable[[], None]:
        if event not in self._handlers:
            self._handlers[event] = []
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)
        self._handlers[event].append(entry)

        def unsubscribe():
            try:
                self._handlers[event].remove(entry)
            except (ValueError, KeyError):
                pass
        return unsubscribe


# -- Factory function --------------------------------------------------------

def federation(config: Optional[FederationConfig] = None) -> Federation:
    """Create a federation instance."""
    return Federation(config)


__all__ = [
    'federation',
    'Federation',
    'FederationConfig',
    'FederationStatus',
    'FactoryCapabilities',
    'FactoryEntry',
    'FactoryHealth',
    'RouteRequest',
    'RouteResult',
    'BroadcastUpdate',
    'BroadcastResult',
]
