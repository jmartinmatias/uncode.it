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

import asyncio
import inspect
import logging
import importlib.util
import os
import re
import unicodedata
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set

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
_l4 = os.path.normpath(os.path.join(_here, '..', '..', 'level-4'))

# -- L6 imports --------------------------------------------------------------

_factory_mod = _load_module('l7_gen_factory', os.path.join(_l6, 'factory', '__init__.py'))
L6Factory = _factory_mod.Factory
L6FactoryConfig = _factory_mod.FactoryConfig
L6BuildTarget = _factory_mod.BuildTarget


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
    max_spawned: int = 100


# -- Helpers -----------------------------------------------------------------

# The rules proved in Lean (Level7.lean, `genesis_*`). Until 29 Nov 2026: a subsystem's primitives
# came in the order of a set (a different order on each run); a gap's primitive was its first word,
# common or not ("the"); the domain name was not cleaned; there was no spawn limit, no destroy(),
# and spawn took no extra config and no analysis made before; the factory template was not used.

_COMMON_WORDS = frozenset("""
a an the and or but in on at to for of with by from is it as be was are been being have has had do
does did will would could should may might shall can need use build create make add get set that
this not no so if then than too very just
""".split())


def _extract_domain_name(spec: str) -> str:
    first = re.split(r'[.\n]', spec)[0].strip()
    return re.sub(r'[^a-zA-Z0-9\s\-_]', '', first)[:50]


def _has_word(section: str) -> bool:
    """Does the sentence hold a word: at least one letter or digit?"""
    return any(unicodedata.category(c)[0] in 'LN' for c in section)


def _decompose_spec(spec: str, known: Set[str]) -> List[Subsystem]:
    # A sentence is a subsystem when it holds a word, however short. (6 Dec 2026: a sentence of
    # three characters or fewer was dropped, so the specs "CRM", "API" and "CRM.\nETL." were
    # refused as having no subsystem, and a longer sentence of signs only, "----", was one.)
    sections = [s.strip() for s in re.split(r'[.\n]+', spec) if _has_word(s)]
    subsystems = []

    for section in sections:
        words = [w for w in re.split(r'[\s\-_,]+', section.lower()) if w]
        mapped = list(dict.fromkeys(w for w in words if w in known))  # each once, in order
        gaps = [section] if not mapped else []

        subsystems.append(Subsystem(
            name=section[:40],
            description=section,
            mapped_primitives=mapped,
            gaps=gaps,
        ))

    return subsystems


def _gap_primitive(gap: str) -> Optional[str]:
    """The primitive a gap stands for: its first word of letters that is not a common word."""
    for word in re.split(r'[\s\-_,]+', gap.lower()):
        if re.fullmatch(r'[a-z]+', word) and word not in _COMMON_WORDS and len(word) > 1:
            return word
    return None


def initial_primitives(analysis: 'DomainAnalysis') -> List[str]:
    """The primitives a factory spawned from this analysis starts with: those of the gaps, each
    once, or ["domain-core"] when there is none."""
    found = [p for p in (_gap_primitive(g) for g in analysis.gaps) if p is not None]
    return list(dict.fromkeys(found)) or ['domain-core']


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
        self._handlers: Dict[str, List[Callable]] = {}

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

    # -- Core API ------------------------------------------------------------

    def analyze(self, domain_spec: str) -> DomainAnalysis:
        if not domain_spec or not domain_spec.strip():
            raise ValueError('Domain spec must not be empty')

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

    async def spawn(self, domain_spec: str, extra_config: Optional[Dict[str, Any]] = None,
                    existing_analysis: Optional[DomainAnalysis] = None) -> SpawnedFactory:
        if not domain_spec or not domain_spec.strip():
            raise ValueError('Domain spec must not be empty')
        if len(self._spawned) >= self._config.max_spawned:
            raise ValueError(f'Maximum spawned factories ({self._config.max_spawned}) reached')

        analysis = existing_analysis or self.analyze(domain_spec)
        if not analysis.subsystems:
            raise ValueError('Domain spec has no subsystem')
        sanitized = re.sub(r'[^a-z0-9\s-]', '', analysis.domain.lower())
        name = re.sub(r'\s+', '-', sanitized.strip())[:30]
        name = f'factory-{name}-{int(time.monotonic() * 1000)}'

        self._emit('factory:spawning', {
            'domain': analysis.domain, 'name': name,
        })

        try:
            targets = [
                L6BuildTarget(name=w, spec=f'Implement {w}', builder_fn=lambda s: f'built:{s}')
                for w in initial_primitives(analysis)
            ]
            # The template's settings, then the extra ones, then this factory's name and targets.
            fields = dict(vars(self._config.factory_template)) if self._config.factory_template is not None else {}
            fields.update(extra_config or {})
            fields.update(name=name, targets=fields.get('targets') or targets)
            factory_cfg = L6FactoryConfig(**fields)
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

    def destroy(self) -> None:
        """Forget every spawned factory and drop every event handler."""
        self._spawned.clear()
        self._handlers.clear()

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

def genesis(config: Optional[GenesisConfig] = None) -> Genesis:
    """Create a genesis instance."""
    return Genesis(config)


__all__ = [
    'genesis',
    'initial_primitives',
    'Genesis',
    'GenesisConfig',
    'GenesisStatus',
    'DomainAnalysis',
    'Subsystem',
    'SpawnedFactory',
]
