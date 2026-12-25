"""
transcender -- Level 9 Primitive

Takes the description of a domain that need not be software (its concepts and what each builds
on) and gives its structure: the concepts in layers, each layer building only on the layers below
it; the concepts no layer can be given to, because they build on each other in a circle; the
software primitive nearest to each concept; and one spec item for each layered concept.

Rewritten 7 Dec 2026 to the one design of the three languages (specs/level-9/transcender/SPEC.md).
Until then this file layered the concepts by how many relationships each had, so the concept that
everything builds on came out on top, and it mapped a concept to a primitive when one name was
inside the other ('roadmap' to 'map').

The rules are proved in Lean on a small model (proofs/lean/Uncode/Level9.lean, `transcender_*`).
This code is tested against them and compared with the Lean definitions; it is not proved.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import math
import time
from dataclasses import dataclass
from typing import Any, Callable, Dict, List, Optional, Tuple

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


# -- Types -------------------------------------------------------------------

BUILDS_ON = 'builds-on'

LAYER_NAMES: Tuple[str, ...] = ('axioms', 'molecules', 'organisms', 'systems', 'intelligence')

DEFAULT_STRICTNESS = 0.3


@dataclass(frozen=True, slots=True)
class DomainConcept:
    """A concept of the domain."""
    id: str
    description: str = ''


@dataclass(frozen=True, slots=True)
class DomainRelationship:
    """`source` relates to `target`. With the kind 'builds-on' (also when the kind is empty),
    `source` builds on `target`."""
    source: str
    target: str
    kind: str = BUILDS_ON


@dataclass(frozen=True, slots=True)
class DomainSpec:
    """The description of a domain."""
    name: str
    description: str = ''
    concepts: Tuple[DomainConcept, ...] = ()
    relationships: Tuple[DomainRelationship, ...] = ()
    constraints: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class AnalyzedConcept:
    """A concept with what it builds on and the constraints that name it."""
    id: str
    description: str = ''
    kind: str = 'atomic'  # 'atomic' when it builds on nothing, else 'compound'
    builds_on: Tuple[str, ...] = ()
    constraints: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class DomainAnalysis:
    """What analyze() gives."""
    domain: str
    concepts: Tuple[AnalyzedConcept, ...] = ()
    relationships: Tuple[DomainRelationship, ...] = ()
    dropped: Tuple[DomainRelationship, ...] = ()


@dataclass(frozen=True, slots=True)
class Layer:
    """One layer: the concepts that build only on the layers below this one."""
    level: int
    name: str
    concepts: Tuple[str, ...] = ()
    description: str = ''


@dataclass(frozen=True, slots=True)
class Decomposition:
    """What decompose() gives."""
    domain: str
    layers: Tuple[Layer, ...] = ()
    unlayered: Tuple[str, ...] = ()
    total_concepts: int = 0


@dataclass(frozen=True, slots=True)
class KnownPrimitive:
    """A software primitive a concept can be mapped to."""
    name: str
    level: int = 0
    tags: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class PrimitiveMapping:
    """The primitive nearest to a concept."""
    concept: str
    primitive: str
    primitive_level: int
    similarity: float


@dataclass(frozen=True, slots=True)
class SpecItem:
    """The spec of one layered concept."""
    concept: str
    layer: int
    layer_name: str
    composed_from: Tuple[str, ...] = ()
    maps_to: Optional[str] = None
    constraints: Tuple[str, ...] = ()
    description: str = ''


@dataclass(frozen=True, slots=True)
class DomainSpecOutput:
    """What generate_spec() gives."""
    domain: str
    analysis: DomainAnalysis
    decomposition: Decomposition
    mappings: Tuple[PrimitiveMapping, ...] = ()
    items: Tuple[SpecItem, ...] = ()
    unmapped: Tuple[str, ...] = ()
    timestamp: float = 0.0


@dataclass
class TranscenderStatus:
    """Counts of what the transcender holds."""
    primitives: int = 0
    analyses: int = 0
    decompositions: int = 0
    specs: int = 0


@dataclass
class TranscenderConfig:
    """Configuration. `mapping_strictness` is the least similarity a mapping needs, 0 to 1."""
    mapping_strictness: float = DEFAULT_STRICTNESS


# -- Pure helpers ------------------------------------------------------------

def _blank(text: Any) -> bool:
    """Not a text, or nothing but spaces, tabs and line ends."""
    return not isinstance(text, str) or all(ch in ' \t\n\r' for ch in text)


def _fold(text: str) -> str:
    """The text with the letters A to Z made small. No other letter is changed."""
    return ''.join(chr(ord(ch) + 32) if 'A' <= ch <= 'Z' else ch for ch in text)


def tokens(text: str) -> List[str]:
    """The different words of a text, in the order they first come: letters A to Z are made small,
    and every other character below U+0080 that is not a letter or a digit ends a word."""
    out: List[str] = []
    word: List[str] = []
    for ch in _fold(text) + ' ':
        if ord(ch) >= 128 or 'a' <= ch <= 'z' or '0' <= ch <= '9':
            word.append(ch)
        elif word:
            w = ''.join(word)
            if w not in out:
                out.append(w)
            word = []
    return out


def layer_name(level: int) -> str:
    """The name of a layer: the five names of the hierarchy, then 'layer-N'."""
    return LAYER_NAMES[level] if level < len(LAYER_NAMES) else 'layer-%d' % level


def layer_rounds(ids: List[str], builds_on: Dict[str, Tuple[str, ...]]) -> Tuple[List[List[str]], List[str]]:
    """The layers and what is left. A round takes the concepts all of whose builds-on are already
    in a layer; the rounds stop when one takes nothing."""
    placed: set = set()
    rest: List[str] = []
    for c in ids:
        if c not in rest:
            rest.append(c)
    layers: List[List[str]] = []
    while True:
        ready = [c for c in rest if all(d in placed for d in builds_on.get(c, ()))]
        if not ready:
            return layers, rest
        layers.append(ready)
        placed.update(ready)
        rest = [c for c in rest if c not in placed]


def similarity_parts(concept_id: str, primitive: KnownPrimitive) -> Tuple[int, int]:
    """How many words the concept and the primitive share, and how many they have together."""
    mine = tokens(concept_id)
    theirs = tokens(primitive.name)
    for tag in primitive.tags:
        for w in tokens(tag):
            if w not in theirs:
                theirs.append(w)
    shared = sum(1 for w in mine if w in theirs)
    return shared, len(mine) + len(theirs) - shared


def similarity(concept_id: str, primitive: KnownPrimitive) -> float:
    """Shared words over all words, 0 to 1; 0 when there is no word at all."""
    shared, total = similarity_parts(concept_id, primitive)
    return shared / total if total else 0.0


def _strictness(value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return DEFAULT_STRICTNESS
    if math.isnan(value) or value < 0 or value > 1:
        return DEFAULT_STRICTNESS
    return float(value)


# -- Transcender -------------------------------------------------------------

class Transcender:
    """Level 9 cross-domain application.

    Usage::

        t = Transcender()
        t.add_primitive(KnownPrimitive('reducer', 1, ('reduce', 'stock')))
        out = t.generate_spec(DomainSpec(name='cooking', concepts=(...), relationships=(...)))
        out.decomposition.layers, out.decomposition.unlayered, out.mappings, out.items
    """

    __slots__ = ('_strict', '_primitives', '_analyses', '_decompositions', '_specs', '_handlers')

    def __init__(self, config: Optional[TranscenderConfig] = None) -> None:
        self._strict: float = _strictness(config.mapping_strictness) if config is not None else DEFAULT_STRICTNESS
        self._primitives: List[KnownPrimitive] = []
        self._analyses: List[DomainAnalysis] = []
        self._decompositions: List[Decomposition] = []
        self._specs: List[DomainSpecOutput] = []
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}

    # -- Events --------------------------------------------------------------

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        # A listener that fails does not stop the others or the call that emitted, as in the emitter
        # (level 2); and the list is copied, so a listener that unsubscribes does not make the next
        # one skipped.
        for fn in list(self._handlers.get(event, [])):
            try:
                out = fn(data)
                if inspect.isawaitable(out):
                    _run_beside(event, out)
            except Exception as exc:
                logging.getLogger(__name__).warning("Error in event listener for '%s': %s", event, exc)

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to an event ('analysis:complete', 'decomposition:complete', 'mapping:found',
        'spec:generated'). Returns the unsubscribe of this subscription and of no other."""
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)  # noqa: E731
        self._handlers.setdefault(event, []).append(entry)

        def unsubscribe() -> None:
            try:
                self._handlers[event].remove(entry)
            except (ValueError, KeyError):
                pass
        return unsubscribe

    # -- Primitives ----------------------------------------------------------

    def add_primitive(self, primitive: KnownPrimitive) -> None:
        """Register a primitive. Refuses an empty name and a name already there."""
        if _blank(getattr(primitive, 'name', None)):
            raise ValueError('Primitive name must be a non-empty string')
        if any(p.name == primitive.name for p in self._primitives):
            raise ValueError("Primitive '%s' already registered" % primitive.name)
        self._primitives.append(primitive)

    def remove_primitive(self, name: str) -> bool:
        """Remove a primitive by name. True exactly when it was there."""
        before = len(self._primitives)
        self._primitives = [p for p in self._primitives if p.name != name]
        return len(self._primitives) < before

    # -- Analysis ------------------------------------------------------------

    def _analysis(self, spec: DomainSpec) -> DomainAnalysis:
        if spec is None or _blank(getattr(spec, 'name', None)):
            raise ValueError('Domain spec name must be a non-empty string')
        ids: List[str] = []
        for c in spec.concepts:
            if _blank(getattr(c, 'id', None)):
                raise ValueError('Concept id must be a non-empty string')
            if c.id in ids:
                raise ValueError("Concept '%s' is given twice" % c.id)
            ids.append(c.id)
        known = set(ids)
        kept = tuple(r for r in spec.relationships if r.source in known and r.target in known)
        dropped = tuple(r for r in spec.relationships if not (r.source in known and r.target in known))
        builds: Dict[str, List[str]] = {i: [] for i in ids}
        for r in kept:
            if (r.kind or BUILDS_ON) == BUILDS_ON and r.target not in builds[r.source]:
                builds[r.source].append(r.target)
        concepts = tuple(
            AnalyzedConcept(
                id=c.id,
                description=c.description,
                kind='compound' if builds[c.id] else 'atomic',
                builds_on=tuple(builds[c.id]),
                constraints=tuple(k for k in spec.constraints if _fold(c.id) in _fold(k)),
            )
            for c in spec.concepts
        )
        return DomainAnalysis(domain=spec.name, concepts=concepts, relationships=kept, dropped=dropped)

    def analyze(self, spec: DomainSpec) -> DomainAnalysis:
        """The concepts with what each builds on. A relationship that names a concept the spec does
        not have is dropped, and listed in `dropped`.

        Raises:
            ValueError: the name is empty, or a concept id is empty or given twice.
        """
        analysis = self._analysis(spec)
        self._analyses.append(analysis)
        self._emit('analysis:complete', {'analysis': analysis})
        return analysis

    # -- Layers --------------------------------------------------------------

    def _decomposition(self, analysis: DomainAnalysis) -> Decomposition:
        ids = [c.id for c in analysis.concepts]
        builds: Dict[str, Tuple[str, ...]] = {}
        for c in analysis.concepts:
            builds.setdefault(c.id, tuple(c.builds_on))
        rounds, rest = layer_rounds(ids, builds)
        layers = tuple(
            Layer(level=i, name=layer_name(i), concepts=tuple(cs),
                  description='%s of the %s domain' % (layer_name(i), analysis.domain))
            for i, cs in enumerate(rounds)
        )
        return Decomposition(domain=analysis.domain, layers=layers, unlayered=tuple(rest),
                             total_concepts=sum(len(cs) for cs in rounds) + len(rest))

    def decompose(self, analysis: DomainAnalysis) -> Decomposition:
        """The concepts in layers. Layer 0 holds the concepts that build on nothing; every other
        layer holds the concepts that build only on the layers below it and on something in the
        layer just below. A concept that builds on itself, round in a circle, or on a concept that
        does, has no layer: it is in `unlayered`."""
        decomposition = self._decomposition(analysis)
        self._decompositions.append(decomposition)
        self._emit('decomposition:complete', {'decomposition': decomposition})
        return decomposition

    # -- Mapping -------------------------------------------------------------

    def _mappings(self, analysis: DomainAnalysis) -> List[PrimitiveMapping]:
        found: List[PrimitiveMapping] = []
        seen: set = set()
        for c in analysis.concepts:
            if c.id in seen:
                continue
            seen.add(c.id)
            best: Optional[KnownPrimitive] = None
            best_score = 0.0
            for p in self._primitives:
                score = similarity(c.id, p)
                if score > best_score:
                    best, best_score = p, score
            if best is not None and best_score >= self._strict:
                found.append(PrimitiveMapping(c.id, best.name, best.level, best_score))
        found.sort(key=lambda m: -m.similarity)  # stable: equals stay in the order of the concepts
        return found

    def map_to_primitives(self, analysis: DomainAnalysis) -> List[PrimitiveMapping]:
        """For each concept the registered primitive most similar to it (the first registered among
        equals), when that similarity is above 0 and at least the strictness. Most similar first."""
        found = self._mappings(analysis)
        for m in found:
            self._emit('mapping:found', {'mapping': m})
        return found

    # -- Spec ----------------------------------------------------------------

    def generate_spec(self, spec: DomainSpec) -> DomainSpecOutput:
        """Analyze, decompose and map, and give one spec item for each layered concept."""
        analysis = self.analyze(spec)
        decomposition = self.decompose(analysis)
        mappings = self.map_to_primitives(analysis)
        by_id = {c.id: c for c in reversed(analysis.concepts)}
        maps = {m.concept: m.primitive for m in mappings}
        items = tuple(
            SpecItem(
                concept=cid,
                layer=layer.level,
                layer_name=layer.name,
                composed_from=by_id[cid].builds_on,
                maps_to=maps.get(cid),
                constraints=by_id[cid].constraints,
                description=by_id[cid].description or "Concept '%s' in the %s of the %s domain" % (cid, layer.name, spec.name),
            )
            for layer in decomposition.layers for cid in layer.concepts
        )
        output = DomainSpecOutput(
            domain=spec.name,
            analysis=analysis,
            decomposition=decomposition,
            mappings=tuple(mappings),
            items=items,
            unmapped=tuple(c.id for c in analysis.concepts if c.id not in maps),
            timestamp=time.time(),
        )
        self._specs.append(output)
        self._emit('spec:generated', {'spec': output})
        return output

    # -- Queries -------------------------------------------------------------

    def analyses(self) -> List[DomainAnalysis]:
        """Every analysis made, oldest first."""
        return list(self._analyses)

    def decompositions(self) -> List[Decomposition]:
        """Every decomposition made, oldest first."""
        return list(self._decompositions)

    def specs(self) -> List[DomainSpecOutput]:
        """Every spec generated, oldest first."""
        return list(self._specs)

    def status(self) -> TranscenderStatus:
        return TranscenderStatus(
            primitives=len(self._primitives),
            analyses=len(self._analyses),
            decompositions=len(self._decompositions),
            specs=len(self._specs),
        )

    def destroy(self) -> None:
        """Forget the primitives, the analyses, decompositions and specs, and the listeners."""
        self._primitives = []
        self._analyses = []
        self._decompositions = []
        self._specs = []
        self._handlers = {}


# -- Factory function --------------------------------------------------------

def transcender(config: Optional[TranscenderConfig] = None) -> Transcender:
    """Create a transcender instance."""
    return Transcender(config)


__all__ = [
    'transcender',
    'Transcender',
    'TranscenderConfig',
    'TranscenderStatus',
    'DomainSpec',
    'DomainConcept',
    'DomainRelationship',
    'DomainAnalysis',
    'AnalyzedConcept',
    'Layer',
    'Decomposition',
    'KnownPrimitive',
    'PrimitiveMapping',
    'SpecItem',
    'DomainSpecOutput',
    'tokens',
    'similarity',
    'layer_name',
    'BUILDS_ON',
    'LAYER_NAMES',
]
