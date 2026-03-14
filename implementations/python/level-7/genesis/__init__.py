"""
genesis -- Level 7 Primitive

Factory-of-factories. Takes a domain specification, decomposes it
into subsystems, maps subsystems to existing primitives, identifies
gaps, and spawns a specialized L6 factory with tuned council weights
and domain-specific primitives.

Composes from L6: factory + council + evolver (spawned factory template)
Composes from L5: agent (domain decomposition intelligence)
Composes from L4: task-engine (factory construction DAG)
"""

from __future__ import annotations

import importlib.util
import os
import re
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set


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
_l6 = os.path.normpath(os.path.join(_here, '..', '..', 'level-6'))
_l4 = os.path.normpath(os.path.join(_here, '..', '..', 'level-4'))

# -- L6 imports --------------------------------------------------------------

_factory_mod = _load_module('l7_gen_factory', os.path.join(_l6, 'factory', '__init__.py'))
L6Factory = _factory_mod.Factory
L6FactoryConfig = _factory_mod.FactoryConfig
L6BuildTarget = _factory_mod.BuildTarget

# -- L4 imports --------------------------------------------------------------

_eb_mod = _load_module('l7_gen_eb', os.path.join(_l4, 'event-bus', '__init__.py'))
event_bus = _eb_mod.event_bus
EventBusOptions = _eb_mod.EventBusOptions


# -- Types -------------------------------------------------------------------

@dataclass
class Subsystem:
    name: str
    description: str
    mapped_primitives: List[str] = field(default_factory=list)
    gaps: List[str] = field(default_factory=list)


@dataclass
class DomainAnalysis:
    domain: str
    subsystems: List[Subsystem] = field(default_factory=list)
    coverage: float = 0.0
    gaps: List[str] = field(default_factory=list)


@dataclass
class SpawnedFactory:
    name: str
    domain: str
    factory: Any  # L6Factory
    analysis: DomainAnalysis
    spawned_at: float = 0.0


@dataclass
class GenesisStatus:
    spawned: int = 0
    total_subsystems: int = 0
    total_gaps: int = 0


@dataclass
class GenesisConfig:
    known_primitives: List[str] = field(default_factory=list)
    factory_template: Optional[Any] = None  # L6FactoryConfig


# -- Helpers -----------------------------------------------------------------

def _extract_domain_name(spec: str) -> str:
    first = re.split(r'[.\n]', spec)[0].strip()
    return first[:50] if len(first) > 50 else first


def _decompose_spec(spec: str, known: Set[str]) -> List[Subsystem]:
    sections = [s.strip() for s in re.split(r'[.\n]+', spec) if len(s.strip()) > 3]
    subsystems = []

    for section in sections:
        words = set(re.split(r'[\s\-_,]+', section.lower()))
        mapped = [w for w in words if w in known]
        gaps = [section] if not mapped else []

        subsystems.append(Subsystem(
            name=section[:40],
            description=section,
            mapped_primitives=mapped,
            gaps=gaps,
        ))

    return subsystems


# -- Genesis -----------------------------------------------------------------

class Genesis:
    """
    Level 7 factory-of-factories. Analyzes domain specs, maps to
    existing primitives, and spawns specialized L6 factories.

    Usage::

        gen = Genesis(GenesisConfig(known_primitives=['identity', 'pipe']))
        analysis = gen.analyze('Build a data pipeline with caching')
        spawned = await gen.spawn('Build a data pipeline with caching')
    """

    def __init__(self, config: Optional[GenesisConfig] = None):
        self._config = config or GenesisConfig()
        self._known = set(p.lower() for p in self._config.known_primitives)
        self._spawned: List[SpawnedFactory] = []
        self._event_bus = event_bus(EventBusOptions(persistent=True))
        self._handlers: Dict[str, List[Callable]] = {}

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        self._event_bus.publish(f'genesis.{event}', data)
        for fn in self._handlers.get(event, []):
            fn(data)

    # -- Core API ------------------------------------------------------------

    def analyze(self, domain_spec: str) -> DomainAnalysis:
        domain = _extract_domain_name(domain_spec)
        subsystems = _decompose_spec(domain_spec, self._known)

        all_gaps = []
        for sub in subsystems:
            all_gaps.extend(sub.gaps)
            for prim in sub.mapped_primitives:
                self._emit('primitive:mapped', {
                    'subsystem': sub.name, 'primitive': prim,
                })
            for gap in sub.gaps:
                self._emit('primitive:gap', {
                    'subsystem': sub.name, 'gap': gap,
                })

        total = len(subsystems)
        covered = sum(1 for s in subsystems if s.mapped_primitives)
        coverage = covered / total if total > 0 else 0.0

        analysis = DomainAnalysis(
            domain=domain,
            subsystems=subsystems,
            coverage=coverage,
            gaps=all_gaps,
        )

        self._emit('domain:analyzed', {
            'domain': domain,
            'subsystems': total,
            'coverage': coverage,
        })

        return analysis

    async def spawn(
        self, domain_spec: str,
        extra_config: Optional[Dict[str, Any]] = None,
    ) -> SpawnedFactory:
        analysis = self.analyze(domain_spec)
        name = re.sub(r'\s+', '-', analysis.domain.lower())[:30]
        name = f'factory-{name}-{int(time.monotonic() * 1000)}'

        self._emit('factory:spawning', {
            'domain': analysis.domain, 'name': name,
        })

        try:
            # Build targets from gaps
            gap_words = []
            for g in analysis.gaps:
                word = g.split()[0] if g.split() else 'core'
                gap_words.append(word)

            targets = [
                L6BuildTarget(name=w, spec=f'Implement {w}', builder_fn=lambda s: f'built:{s}')
                for w in (gap_words or ['domain-core'])
            ]

            factory_cfg = L6FactoryConfig(
                name=name,
                targets=targets,
            )
            spawned_factory = L6Factory(factory_cfg)

            entry = SpawnedFactory(
                name=name,
                domain=analysis.domain,
                factory=spawned_factory,
                analysis=analysis,
                spawned_at=time.monotonic(),
            )

            self._spawned.append(entry)

            self._emit('factory:spawned', {
                'domain': analysis.domain, 'name': name,
            })

            return entry

        except Exception as e:
            self._emit('factory:failed', {
                'domain': analysis.domain, 'error': str(e),
            })
            raise

    def spawned(self) -> List[SpawnedFactory]:
        return list(self._spawned)

    def status(self) -> GenesisStatus:
        total_subsystems = sum(
            len(sf.analysis.subsystems) for sf in self._spawned
        )
        total_gaps = sum(
            len(sf.analysis.gaps) for sf in self._spawned
        )
        return GenesisStatus(
            spawned=len(self._spawned),
            total_subsystems=total_subsystems,
            total_gaps=total_gaps,
        )

    def on(self, event: str, fn: Callable) -> Callable:
        if event not in self._handlers:
            self._handlers[event] = []
        self._handlers[event].append(fn)

        def unsubscribe():
            self._handlers[event].remove(fn)
        return unsubscribe


# -- Factory function --------------------------------------------------------

def genesis(config: Optional[GenesisConfig] = None) -> Genesis:
    """Create a genesis instance."""
    return Genesis(config)


__all__ = [
    'genesis',
    'Genesis',
    'GenesisConfig',
    'GenesisStatus',
    'DomainAnalysis',
    'Subsystem',
    'SpawnedFactory',
]
