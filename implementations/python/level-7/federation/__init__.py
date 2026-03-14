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
import importlib.util
import os
import sys
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set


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
        for fn in self._handlers.get(event, []):
            fn(data)

    # -- Factory management --------------------------------------------------

    def add_factory(
        self, name: str, factory_instance: Any,
        capabilities: FactoryCapabilities,
    ) -> None:
        if not name or not name.strip():
            raise ValueError('Factory name must not be empty')
        if not hasattr(factory_instance, 'build_one'):
            raise TypeError('Factory must have a build_one method')
        if not hasattr(factory_instance, 'status'):
            raise TypeError('Factory must have a status method')

        self._pool[name] = FactoryEntry(
            name=name,
            factory=factory_instance,
            capabilities=capabilities,
            last_active=time.monotonic(),
        )
        self._emit('factory:added', {'name': name})

    def remove_factory(self, name: str) -> bool:
        if name in self._pool:
            del self._pool[name]
            self._emit('factory:removed', {'name': name})
            return True
        return False

    def factory_names(self) -> List[str]:
        return list(self._pool.keys())

    # -- Routing -------------------------------------------------------------

    def _score_factory(self, entry: FactoryEntry, request: RouteRequest) -> float:
        if entry.health == FactoryHealth.OFFLINE:
            return -1.0

        # Language match is required
        if request.lang not in set(entry.capabilities.languages):
            return -1.0

        score = 10.0  # base score for language match
        if request.level in set(entry.capabilities.levels):
            score += 10
        if request.domain and entry.capabilities.domain == request.domain:
            score += 20
        if entry.health == FactoryHealth.DEGRADED:
            score -= 5
        if self._config.routing_strategy == 'load':
            score -= entry.build_count

        return score

    def _select_factory(self, request: RouteRequest) -> Optional[FactoryEntry]:
        best = None
        best_score = -float('inf')
        for entry in self._pool.values():
            s = self._score_factory(entry, request)
            if s > best_score:
                best_score = s
                best = entry
        return best if best_score > 0 else None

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
        self._handlers[event].append(fn)

        def unsubscribe():
            try:
                self._handlers[event].remove(fn)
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
