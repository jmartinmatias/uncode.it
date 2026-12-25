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

import asyncio
import inspect
import logging
import copy
import importlib.util
import os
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


def _is_word_char(c: str) -> bool:
    return unicodedata.category(c)[0] in 'LMN'


def _tokenize(text: str) -> List[str]:
    """The words of a text, in lower case: runs of letters and digits (with the marks that belong to
    a letter, such as an accent written apart), cut at every other character. (6 Dec 2026: the cut
    was at white space and `- _ , . : ;` only, so "email" was not a word of "(email, url)" nor "key"
    of "Key/value"; Go cut at the space character alone, so the three disagreed on a description
    with a newline or a tab in it.)"""
    words, word = [], []
    for c in text.lower():
        if _is_word_char(c):
            word.append(c)
        elif word:
            words.append(''.join(word))
            word = []
    if word:
        words.append(''.join(word))
    return words


def _words(meta: PrimitiveMetadata) -> Set[str]:
    return set(_tokenize(' '.join([meta.name, meta.description, *meta.tags, *meta.composes_from])))


PREFIX = 5


def _matches(a: str, b: str) -> bool:
    """A query word matches an entry word when they are equal, or when their first five characters
    are the same (7 Dec 2026: "approve" finds "approval", "valid" finds "validator"). A word of fewer
    than five characters matches whole words only ("id" does not match "identity"). Characters are
    counted in the lowered words, as code points. Until 7 Dec 2026: equal words only."""
    return a == b or (len(a) >= PREFIX and a[:PREFIX] == b[:PREFIX])


def _hits(words: Set[str], token: str) -> bool:
    return token in words or any(_matches(token, w) for w in words)


def _distinct(tokens: List[str]) -> List[str]:
    return list(dict.fromkeys(tokens))


def _scores(tokens: List[str], live: List[RegistryEntry]) -> List[int]:
    """The score of each live entry, in the order given: the sum, over the distinct query words that
    match one of its words, of the word's weight, twice when the word matches a word of its name.
    The weight of a word is the number of live entries divided by the number of live entries it
    matches (whole division), so a rare word weighs more and a word that matches nothing weighs
    nothing. (Until 7 Dec 2026 the score was the number of query words among the entry's words:
    "that" weighed as much as "crash", and a name as much as a word of a description.)"""
    words = [_words(e.primitive) for e in live]
    name_words = [set(_tokenize(e.primitive.name)) for e in live]
    scores = [0] * len(live)
    for token in _distinct(tokens):
        hit = [i for i in range(len(live)) if _hits(words[i], token)]
        if not hit:
            continue
        weight = len(live) // len(hit)
        for i in hit:
            scores[i] += weight * (2 if _hits(name_words[i], token) else 1)
    return scores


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

    # A publish or a deprecate changes the number of live entries and the entries a word matches, so
    # the weight of every word: every cached search is stale, not only those that named the entry.
    def _invalidate_cache(self) -> None:
        self._search_cache.clear()

    # -- Core API ------------------------------------------------------------

    # The rules proved in Lean (Level7.lean, `registry_*`). Until 29 Nov 2026: a name with ":" got in;
    # a primitive was recorded as a dependent only of the entries already published, and republishing
    # an entry lost its dependents; deprecate left the search cache as it was, so a search could give
    # a deprecated entry; resolve with a language gave deprecated entries; the catalog kept the
    # caller's own object, so changing it after publish changed the catalog.

    def _copy(self, entry: RegistryEntry) -> RegistryEntry:
        out = copy.deepcopy(entry)
        out.dependents = self.dependents(entry.primitive.name)
        return out

    def publish(self, primitive: PrimitiveMetadata) -> RegistryEntry:
        if not primitive.name or not primitive.name.strip():
            raise ValueError('Primitive name must not be empty')
        if ':' in primitive.name:
            raise ValueError('Primitive name must not contain ":"')
        if not (0 <= primitive.level <= 10):
            raise ValueError(f'Level must be 0-10, got {primitive.level}')

        stored = copy.deepcopy(primitive)
        if stored.locked_at is None:
            stored.locked_at = time.monotonic()
        # The same name and language is replaced in its place (a dict keeps the place of a key).
        self._catalog[_entry_key(stored.name, stored.lang)] = RegistryEntry(primitive=stored)
        self._invalidate_cache()

        self._emit('primitive:published', {
            'name': stored.name,
            'level': stored.level,
            'lang': stored.lang,
        })
        return self._copy(self._catalog[_entry_key(stored.name, stored.lang)])

    def find(self, query: str) -> List[RegistryEntry]:
        if len(query) > 1000:
            query = query[:1000]

        cached = self._search_cache.get(query)
        if cached is not None:
            self._emit('search:hit', {'query': query, 'results': len(cached)})
            return [self._copy(e) for e in cached]

        live = [e for e in self._catalog.values() if not e.deprecated]
        scored = [(score, entry) for score, entry in zip(_scores(_tokenize(query), live), live) if score > 0]
        scored.sort(key=lambda x: x[0], reverse=True)  # stable: ties in catalog order
        results = [e for _, e in scored[:self._config.max_results]]

        if len(self._search_cache) >= 1000:
            self._search_cache.clear()
        self._search_cache[query] = results

        if results:
            self._emit('search:hit', {'query': query, 'results': len(results)})
        else:
            self._emit('search:miss', {'query': query})

        return [self._copy(e) for e in results]

    def resolve(self, name: str, lang: Optional[str] = None) -> Optional[RegistryEntry]:
        for entry in self._catalog.values():
            if entry.primitive.name == name and not entry.deprecated and (lang is None or entry.primitive.lang == lang):
                return self._copy(entry)
        return None

    def dependents(self, name: str) -> List[str]:
        """The live entries that compose from `name`, in catalog order, each name once."""
        out: List[str] = []
        for entry in self._catalog.values():
            if not entry.deprecated and name in entry.primitive.composes_from and entry.primitive.name not in out:
                out.append(entry.primitive.name)
        return out

    def check_breaking(self, name: str, new_composes_from: List[str]) -> List[BreakingChange]:
        """One change for each dependent of `name`, when republishing it with `new_composes_from`
        would remove something it composes from."""
        removed: List[str] = []
        for entry in self._catalog.values():
            if entry.primitive.name == name:
                for c in entry.primitive.composes_from:
                    if c not in new_composes_from and c not in removed:
                        removed.append(c)
        changes = [BreakingChange(primitive=name, dependent=d, reason=f'Removed: {", ".join(removed)}')
                   for d in (self.dependents(name) if removed else [])]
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
            self._invalidate_cache()
            self._emit('primitive:deprecated', {'name': name})
        return found

    def list(self) -> List[RegistryEntry]:
        """Every entry that is not deprecated, in catalog order."""
        return [self._copy(e) for e in self._catalog.values() if not e.deprecated]

    def status(self) -> RegistryStatus:
        """All entries, the deprecated ones, and the dependencies of the live ones (each once per entry)."""
        live = [e for e in self._catalog.values() if not e.deprecated]
        return RegistryStatus(
            total_primitives=len(self._catalog),
            total_dependencies=sum(len(set(e.primitive.composes_from)) for e in live),
            deprecated=len(self._catalog) - len(live),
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
