"""
registry -- Level 7 Primitive

Semantic primitive marketplace. Stores locked primitives with
composition graphs and metadata. Supports semantic search, lineage
tracking, and breaking change detection.

Composes from L5: web-service (registry API surface)
Composes from L4: data-pipeline (indexing and ingestion)
Composes from L3: store (primitive catalog), cache (search caching)
Composes from L2: matcher (semantic matching)
"""

from __future__ import annotations

import copy
import importlib.util
import os
import re
import sys
import time
from dataclasses import dataclass, field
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
_l4 = os.path.normpath(os.path.join(_here, '..', '..', 'level-4'))


# -- Types -------------------------------------------------------------------

@dataclass
class PrimitiveMetadata:
    name: str
    level: int
    lang: str
    version: int = 1
    composes_from: List[str] = field(default_factory=list)
    tags: List[str] = field(default_factory=list)
    description: str = ''
    code: Optional[str] = None
    score: Optional[float] = None
    locked_at: Optional[float] = None


@dataclass
class RegistryEntry:
    primitive: PrimitiveMetadata
    dependents: List[str] = field(default_factory=list)
    deprecated: bool = False


@dataclass
class BreakingChange:
    primitive: str
    dependent: str
    reason: str


@dataclass
class RegistryStatus:
    total_primitives: int = 0
    total_dependencies: int = 0
    deprecated: int = 0


@dataclass
class RegistryConfig:
    max_results: int = 10


# -- Helpers -----------------------------------------------------------------

def _entry_key(name: str, lang: str) -> str:
    return f'{lang}:{name}'


def _tokenize(text: str) -> List[str]:
    return [t for t in re.split(r'[\s\-_,.:;]+', text.lower()) if len(t) > 0]


def _match_score(tokens: List[str], meta: PrimitiveMetadata) -> int:
    haystack = ' '.join([
        meta.name, meta.description,
        *meta.tags, *meta.composes_from,
    ]).lower()
    return sum(1 for t in tokens if t in haystack)


# -- Registry ----------------------------------------------------------------

class Registry:
    """
    Level 7 semantic primitive marketplace. Stores, searches, and
    tracks lineage of locked primitives.

    Usage::

        reg = Registry()
        reg.publish(PrimitiveMetadata(name='identity', level=0, lang='python'))
        results = reg.find('identity function')
    """

    def __init__(self, config: Optional[RegistryConfig] = None):
        self._config = config or RegistryConfig()
        self._catalog: Dict[str, RegistryEntry] = {}
        self._search_cache: Dict[str, List[RegistryEntry]] = {}
        self._handlers: Dict[str, List[Callable]] = {}

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        for fn in self._handlers.get(event, []):
            fn(data)

    def _invalidate_cache(self) -> None:
        self._search_cache.clear()

    # -- Core API ------------------------------------------------------------

    def publish(self, primitive: PrimitiveMetadata) -> RegistryEntry:
        if not primitive.name or not primitive.name.strip():
            raise ValueError('Primitive name must not be empty')
        if not (0 <= primitive.level <= 7):
            raise ValueError(f'Level must be 0-7, got {primitive.level}')

        key = _entry_key(primitive.name, primitive.lang)
        if primitive.locked_at is None:
            primitive.locked_at = time.monotonic()

        entry = RegistryEntry(primitive=primitive)
        self._catalog[key] = entry
        self._invalidate_cache()

        # Track dependents
        for dep in primitive.composes_from:
            for existing in self._catalog.values():
                if (existing.primitive.name == dep
                        and primitive.name not in existing.dependents):
                    existing.dependents.append(primitive.name)

        self._emit('primitive:published', {
            'name': primitive.name,
            'level': primitive.level,
            'lang': primitive.lang,
        })
        return entry

    def find(self, query: str) -> List[RegistryEntry]:
        if len(query) > 1000:
            query = query[:1000]

        cached = self._search_cache.get(query)
        if cached is not None:
            self._emit('search:hit', {'query': query, 'results': len(cached)})
            return [copy.deepcopy(e) for e in cached]

        tokens = _tokenize(query)
        scored = []
        for entry in self._catalog.values():
            if entry.deprecated:
                continue
            score = _match_score(tokens, entry.primitive)
            if score > 0:
                scored.append((score, entry))

        scored.sort(key=lambda x: x[0], reverse=True)
        results = [e for _, e in scored[:self._config.max_results]]

        self._search_cache[query] = results

        if results:
            self._emit('search:hit', {'query': query, 'results': len(results)})
        else:
            self._emit('search:miss', {'query': query})

        return [copy.deepcopy(e) for e in results]

    def resolve(self, name: str, lang: Optional[str] = None) -> Optional[RegistryEntry]:
        if lang is not None:
            entry = self._catalog.get(_entry_key(name, lang))
            return copy.deepcopy(entry) if entry is not None else None

        for entry in self._catalog.values():
            if entry.primitive.name == name and not entry.deprecated:
                return copy.deepcopy(entry)
        return None

    def dependents(self, name: str) -> List[str]:
        deps: Set[str] = set()
        for entry in self._catalog.values():
            if entry.primitive.name == name:
                deps.update(entry.dependents)
        return list(deps)

    def check_breaking(self, name: str, new_composes_from: List[str]) -> List[BreakingChange]:
        changes = []
        deps = self.dependents(name)

        if deps:
            for entry in self._catalog.values():
                if entry.primitive.name == name:
                    removed = [c for c in entry.primitive.composes_from
                               if c not in new_composes_from]
                    if removed:
                        for dep in deps:
                            changes.append(BreakingChange(
                                primitive=name,
                                dependent=dep,
                                reason=f'Removed: {", ".join(removed)}',
                            ))

        if changes:
            self._emit('breaking:detected', {
                'primitive': name,
                'affected_count': len(changes),
            })

        return changes

    def deprecate(self, name: str) -> bool:
        found = False
        for entry in self._catalog.values():
            if entry.primitive.name == name:
                entry.deprecated = True
                found = True
        if found:
            self._emit('primitive:deprecated', {'name': name})
        return found

    def status(self) -> RegistryStatus:
        total = len(self._catalog)
        total_deps = sum(len(e.dependents) for e in self._catalog.values())
        deprecated = sum(1 for e in self._catalog.values() if e.deprecated)
        return RegistryStatus(
            total_primitives=total,
            total_dependencies=total_deps,
            deprecated=deprecated,
        )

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

def registry(config: Optional[RegistryConfig] = None) -> Registry:
    """Create a registry instance."""
    return Registry(config)


__all__ = [
    'registry',
    'Registry',
    'RegistryConfig',
    'RegistryStatus',
    'PrimitiveMetadata',
    'RegistryEntry',
    'BreakingChange',
]
