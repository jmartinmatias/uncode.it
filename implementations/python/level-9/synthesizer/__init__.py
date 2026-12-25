"""
synthesizer -- Level 9 Primitive

Takes domains, each a set of primitives with properties and the relationships
between them. For every two domains it maps primitives of the first to
primitives of the second, one to one, by how alike they are. A primitive left
without a partner is a gap. Each mapped pair gives a fusion or a bridge, each
gap a transposition into the other domain; of those that are novel enough the
most novel are kept, up to a cap.

The rules are proved in Lean on a small model (proofs/lean/Uncode/Level9.lean,
synthesizer_*), and this code is compared with those definitions by
scripts/synthesizer_diff.py.

Until 7 Dec 2026 the three languages held three designs under this name. The
TypeScript one was the nearest to the spec's purpose and shared its shape with
this file, so it is now the design in every language. What this file had of
its own is gone: tags, the exact/partial/analogical classes (an isomorphism
now says how many relationships it carries and whether it is exact), the
structural-asymmetry gaps and the quality tiers.

Composes from L8: observer (what is alike across ecosystems),
                  discoverer (gaps)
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

@dataclass(frozen=True, slots=True)
class Primitive:
    """A primitive of a domain. Its properties are a set: one listed twice counts once."""
    name: str
    properties: Tuple[str, ...] = ()
    description: str = ''


@dataclass(frozen=True, slots=True)
class Relationship:
    """A relationship from one primitive of a domain to another, of a kind."""
    source: str
    target: str
    kind: str = 'composes'


@dataclass(frozen=True, slots=True)
class Domain:
    """A domain: its id, its name, its primitives and the relationships between them."""
    id: str
    name: str
    primitives: Tuple[Primitive, ...] = ()
    relationships: Tuple[Relationship, ...] = ()


@dataclass(frozen=True, slots=True)
class PrimitiveMapping:
    """One mapped pair: a primitive of the first domain and its partner in the second."""
    primitive_a: str
    primitive_b: str
    shared_properties: Tuple[str, ...] = ()
    structural_similarity: float = 0.0


@dataclass(frozen=True, slots=True)
class Isomorphism:
    """The mapping between two domains. `preserved` is how many relationships of the first
    domain the mapping carries onto relationships of the second. `exact` is true when no
    primitive of either domain is left out and every relationship of each is one of the other."""
    domain_a: str
    domain_b: str
    mappings: Tuple[PrimitiveMapping, ...] = ()
    confidence: float = 0.0
    preserved: int = 0
    exact: bool = False


@dataclass(frozen=True, slots=True)
class SynthesisGap:
    """A primitive of the source domain that the mapping to the target domain leaves out."""
    target_domain: str
    source_domain: str
    missing_concept: str
    analogous_concept: str
    reason: str


@dataclass(frozen=True, slots=True)
class HybridAbstraction:
    """An abstraction: a 'fusion' or a 'bridge' of two mapped concepts, or the 'transpose' of
    one concept into the other domain. `source_domains` is (first, second) for a fusion or a
    bridge and (from, into) for a transpose; `source_concepts` holds two names or one."""
    kind: str
    name: str
    description: str
    source_domains: Tuple[str, ...]
    source_concepts: Tuple[str, ...]
    novelty: float = 0.0
    utility: float = 0.0
    feasibility: float = 0.0


@dataclass(frozen=True, slots=True)
class SynthesisSnapshot:
    """What one synthesize() found."""
    timestamp: float
    domains_analyzed: int
    isomorphisms: Tuple[Isomorphism, ...] = ()
    gaps: Tuple[SynthesisGap, ...] = ()
    abstractions: Tuple[HybridAbstraction, ...] = ()


@dataclass
class SynthesizerStatus:
    """The counts: the domains held, what the last calls found, the snapshots kept."""
    domains: int = 0
    isomorphisms: int = 0
    gaps: int = 0
    abstractions: int = 0
    snapshots: int = 0


@dataclass
class SynthesizerConfig:
    """Configuration. A value that makes no sense counts as the default."""
    similarity_threshold: float = 0.3
    novelty_threshold: float = 0.2
    max_abstractions: int = 20
    max_snapshots: int = 50


# -- The model (Level9.lean) --------------------------------------------------
# Scores are whole thousandths in here, so that the three languages agree to the last digit.

def _unique(items: Any) -> Tuple[Any, ...]:
    return tuple(dict.fromkeys(items))


def _score(s: int, u: int, m: int, big_m: int) -> int:
    """syScore: six tenths of s/u plus four tenths of m/M, in thousandths, a half going up."""
    u1 = max(u, 1)
    m1 = max(big_m, 1)
    num = 6 * s * m1 + 4 * m * u1
    den = 10 * u1 * m1
    return (2000 * num + den) // (2 * den)


def _signatures(domain: Domain) -> Dict[str, Dict[Tuple[str, str], int]]:
    """For each primitive, how many relationships of each kind leave it and arrive at it."""
    sig: Dict[str, Dict[Tuple[str, str], int]] = {p.name: {} for p in domain.primitives}
    for r in domain.relationships:
        out = sig.setdefault(r.source, {})
        out[('out', r.kind)] = out.get(('out', r.kind), 0) + 1
        into = sig.setdefault(r.target, {})
        into[('in', r.kind)] = into.get(('in', r.kind), 0) + 1
    return sig


def _similarity(pa: Primitive, pb: Primitive, sig_a: Dict[Tuple[str, str], int],
                sig_b: Dict[Tuple[str, str], int]) -> int:
    """sySim: the similarity of two primitives, in thousandths."""
    props_b = set(pb.properties)
    shared = sum(1 for x in pa.properties if x in props_b)
    union = len(pa.properties) + len(pb.properties) - shared
    low = high = 0
    for key in set(sig_a) | set(sig_b):
        va, vb = sig_a.get(key, 0), sig_b.get(key, 0)
        low += min(va, vb)
        high += max(va, vb)
    return _score(shared, union, low, high)


def _passes(k: int, threshold: float) -> bool:
    return k > 0 and k / 1000 >= threshold


def _map(a: Domain, b: Domain, threshold: float) -> List[Tuple[Primitive, Primitive, int]]:
    """syMap: each primitive of `a` in turn takes the best of `b` that is still free."""
    sig_a, sig_b = _signatures(a), _signatures(b)
    used: set = set()
    pairs: List[Tuple[Primitive, Primitive, int]] = []
    for pa in a.primitives:
        best: Optional[Primitive] = None
        best_k = 0
        for pb in b.primitives:
            if pb.name in used:
                continue
            k = _similarity(pa, pb, sig_a[pa.name], sig_b[pb.name])
            if k > best_k and _passes(k, threshold):
                best, best_k = pb, k
        if best is not None:
            used.add(best.name)
            pairs.append((pa, best, best_k))
    return pairs


def _isomorphism(a: Domain, b: Domain, pairs: List[Tuple[Primitive, Primitive, int]]) -> Isomorphism:
    to_b = {pa.name: pb.name for pa, pb, _ in pairs}
    to_a = {pb.name: pa.name for pa, pb, _ in pairs}
    rels_a = {(r.source, r.target, r.kind) for r in a.relationships}
    rels_b = {(r.source, r.target, r.kind) for r in b.relationships}
    carried = sum(1 for (s, t, k) in rels_a if s in to_b and t in to_b and (to_b[s], to_b[t], k) in rels_b)
    back = sum(1 for (s, t, k) in rels_b if s in to_a and t in to_a and (to_a[s], to_a[t], k) in rels_a)
    exact = (len(pairs) == len(a.primitives) == len(b.primitives)
             and carried == len(rels_a) and back == len(rels_b))
    total = sum(k for _, _, k in pairs)
    confidence = (2 * total + len(pairs)) // (2 * len(pairs))
    return Isomorphism(
        domain_a=a.id,
        domain_b=b.id,
        mappings=tuple(
            PrimitiveMapping(
                primitive_a=pa.name,
                primitive_b=pb.name,
                shared_properties=tuple(x for x in pa.properties if x in set(pb.properties)),
                structural_similarity=k / 1000,
            ) for pa, pb, k in pairs),
        confidence=confidence / 1000,
        preserved=carried,
        exact=exact,
    )


def _gap(source: Domain, target: Domain, name: str) -> SynthesisGap:
    return SynthesisGap(
        target_domain=target.id,
        source_domain=source.id,
        missing_concept=f'{name}-in-{target.id}',
        analogous_concept=name,
        reason=f"Concept '{name}' from '{source.id}' has no partner in '{target.id}'",
    )


def _of_pair(a: Domain, b: Domain, pa: str, pb: str, k: int) -> List[Tuple[int, HybridAbstraction]]:
    """syOfPair: a fusion from a score of 500, a bridge above 200, else nothing."""
    if k >= 500:
        return [(1000 - k // 2, HybridAbstraction(
            kind='fusion',
            name=f'{pa}-{pb}-fusion',
            description=f"Fusion of '{pa}' ({a.id}) and '{pb}' ({b.id}) leveraging shared structure",
            source_domains=(a.id, b.id),
            source_concepts=(pa, pb),
            novelty=(1000 - k // 2) / 1000,
            utility=k / 1000,
            feasibility=((k + 1001) // 2) / 1000,
        ))]
    if k > 200:
        return [(1200 - k, HybridAbstraction(
            kind='bridge',
            name=f'{pa}-to-{pb}-bridge',
            description=f"Bridge connecting '{pa}' ({a.id}) to '{pb}' ({b.id})",
            source_domains=(a.id, b.id),
            source_concepts=(pa, pb),
            novelty=(1200 - k) / 1000,
            utility=(500 + (3 * k + 5) // 10) / 1000,
            feasibility=(k + 300) / 1000,
        ))]
    return []


def _of_gap(gap: SynthesisGap) -> Tuple[int, HybridAbstraction]:
    return (800, HybridAbstraction(
        kind='transpose',
        name=f'{gap.analogous_concept}-transposed-to-{gap.target_domain}',
        description=(f"Transposition of '{gap.analogous_concept}' from "
                     f"'{gap.source_domain}' into '{gap.target_domain}'"),
        source_domains=(gap.source_domain, gap.target_domain),
        source_concepts=(gap.analogous_concept,),
        novelty=0.8,
        utility=0.6,
        feasibility=0.5,
    ))


def analyze(
    domains: List[Domain],
    similarity_threshold: float = 0.3,
    novelty_threshold: float = 0.2,
    max_abstractions: int = 20,
) -> Tuple[List[Isomorphism], List[SynthesisGap], List[HybridAbstraction]]:
    """The isomorphisms, the gaps and the abstractions of a list of domains, every two of them
    in the order of the list (Level9.lean: syMap, syGapsA, syGapsB, syCands, syKeep). The domains
    are taken as add_domain leaves them: no two primitives of one name, no relationship twice."""
    isos: List[Isomorphism] = []
    gaps: List[SynthesisGap] = []
    from_pairs: List[Tuple[int, HybridAbstraction]] = []
    for i, a in enumerate(domains):
        for b in domains[i + 1:]:
            pairs = _map(a, b, similarity_threshold)
            if pairs:
                isos.append(_isomorphism(a, b, pairs))
            for pa, pb, k in pairs:
                from_pairs.extend(_of_pair(a, b, pa.name, pb.name, k))
            mapped_a = {pa.name for pa, _, _ in pairs}
            mapped_b = {pb.name for _, pb, _ in pairs}
            gaps.extend(_gap(a, b, p.name) for p in a.primitives if p.name not in mapped_a)
            gaps.extend(_gap(b, a, p.name) for p in b.primitives if p.name not in mapped_b)
    candidates = from_pairs + [_of_gap(g) for g in gaps]
    novel = [c for c in candidates if c[0] / 1000 >= novelty_threshold]
    novel.sort(key=lambda c: -c[0])   # stable: those of the same novelty stay in their order
    return isos, gaps, [c[1] for c in novel[:max_abstractions]]


def _normal(domain: Domain) -> Domain:
    """The domain as it is kept: tuples, each property once, each relationship once.
    Raises ValueError when the domain cannot be taken."""
    if domain is None:
        raise ValueError('Domain must not be None')
    if not isinstance(getattr(domain, 'id', None), str) or not domain.id:
        raise ValueError('Domain id must be a non-empty string')
    if not isinstance(getattr(domain, 'name', None), str) or not domain.name:
        raise ValueError('Domain name must be a non-empty string')
    prims: List[Primitive] = []
    names: set = set()
    for p in domain.primitives or ():
        if not isinstance(p.name, str) or not p.name:
            raise ValueError(f"Domain '{domain.id}': a primitive name must be a non-empty string")
        if p.name in names:
            raise ValueError(f"Domain '{domain.id}': two primitives are named '{p.name}'")
        names.add(p.name)
        prims.append(Primitive(name=p.name, properties=_unique(p.properties or ()), description=p.description))
    for r in domain.relationships or ():
        for end in (r.source, r.target):
            if end not in names:
                raise ValueError(f"Domain '{domain.id}': relationship end '{end}' is not one of its primitives")
    rels = _unique(Relationship(r.source, r.target, r.kind) for r in domain.relationships or ())
    return Domain(id=domain.id, name=domain.name, primitives=tuple(prims), relationships=rels)


def _fraction(value: Any, default: float) -> float:
    ok = isinstance(value, (int, float)) and not isinstance(value, bool) and not math.isnan(value) and 0 <= value <= 1
    return float(value) if ok else default


def _count(value: Any, default: int) -> int:
    ok = isinstance(value, int) and not isinstance(value, bool) and value >= 1
    return value if ok else default


# -- Synthesizer -------------------------------------------------------------

class Synthesizer:
    """Level 9 trans-domain creation.

    Usage::

        syn = Synthesizer()
        syn.add_domain(domain_a)
        syn.add_domain(domain_b)
        snapshot = syn.synthesize()
    """

    __slots__ = (
        '_similarity', '_novelty', '_max_abstractions', '_max_snapshots', '_domains',
        '_isomorphisms', '_gaps', '_abstractions', '_snapshots', '_handlers',
    )

    def __init__(self, config: Optional[SynthesizerConfig] = None) -> None:
        config = config or SynthesizerConfig()
        self._similarity: float = _fraction(config.similarity_threshold, 0.3)
        self._novelty: float = _fraction(config.novelty_threshold, 0.2)
        self._max_abstractions: int = _count(config.max_abstractions, 20)
        self._max_snapshots: int = _count(config.max_snapshots, 50)
        self._domains: Dict[str, Domain] = {}
        self._isomorphisms: List[Isomorphism] = []
        self._gaps: List[SynthesisGap] = []
        self._abstractions: List[HybridAbstraction] = []
        self._snapshots: List[SynthesisSnapshot] = []
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}

    # -- Event emission ------------------------------------------------------

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        """Dispatch an event to all registered handlers."""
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

    # -- Domains -------------------------------------------------------------

    def add_domain(self, domain: Domain) -> Domain:
        """Take a domain. One of the same id is replaced, and keeps its place in the order.

        Returns the domain as it is kept. Raises ValueError when the id or the name is empty, when
        two primitives have one name, or when a relationship has an end that is not a primitive
        of the domain; nothing is changed then.
        """
        kept = _normal(domain)
        self._domains[kept.id] = kept
        self._emit('domain:added', {'id': kept.id})
        return kept

    def remove_domain(self, domain_id: str) -> bool:
        """Remove a domain. True exactly when a domain of that id was there."""
        if domain_id in self._domains:
            del self._domains[domain_id]
            self._emit('domain:removed', {'id': domain_id})
            return True
        return False

    def domain_ids(self) -> List[str]:
        """The ids of the domains, in the order they were first added."""
        return list(self._domains.keys())

    # -- The three steps, each on the domains as they are now ------------------

    def _analyze(self) -> Tuple[List[Isomorphism], List[SynthesisGap], List[HybridAbstraction]]:
        return analyze(list(self._domains.values()), self._similarity, self._novelty, self._max_abstractions)

    def find_isomorphisms(self) -> List[Isomorphism]:
        """The mapping of every two domains that has at least one pair."""
        isos = self._analyze()[0]
        self._isomorphisms = isos
        for iso in isos:
            self._emit('isomorphism:found', {'isomorphism': iso})
        return list(isos)

    def identify_gaps(self) -> List[SynthesisGap]:
        """For every two domains, the primitives of each that the mapping leaves out."""
        gaps = self._analyze()[1]
        self._gaps = gaps
        for gap in gaps:
            self._emit('gap:identified', {'gap': gap})
        return list(gaps)

    def generate_abstractions(self) -> List[HybridAbstraction]:
        """The abstractions novel enough, most novel first, no more than max_abstractions."""
        abstractions = self._analyze()[2]
        self._abstractions = abstractions
        for ab in abstractions:
            self._emit('abstraction:generated', {'abstraction': ab})
        return list(abstractions)

    def synthesize(self) -> SynthesisSnapshot:
        """The three steps at once, kept as a snapshot."""
        isos, gaps, abstractions = self._analyze()
        self._isomorphisms, self._gaps, self._abstractions = isos, gaps, abstractions
        snapshot = SynthesisSnapshot(
            timestamp=time.time(),
            domains_analyzed=len(self._domains),
            isomorphisms=tuple(isos),
            gaps=tuple(gaps),
            abstractions=tuple(abstractions),
        )
        self._snapshots.append(snapshot)
        if len(self._snapshots) > self._max_snapshots:
            del self._snapshots[0]
        for iso in isos:
            self._emit('isomorphism:found', {'isomorphism': iso})
        for gap in gaps:
            self._emit('gap:identified', {'gap': gap})
        for ab in abstractions:
            self._emit('abstraction:generated', {'abstraction': ab})
        self._emit('synthesis:complete', {'snapshot': snapshot})
        return snapshot

    # -- Queries -------------------------------------------------------------

    def isomorphisms(self) -> List[Isomorphism]:
        """What the last find_isomorphisms() or synthesize() found."""
        return list(self._isomorphisms)

    def gaps(self) -> List[SynthesisGap]:
        """What the last identify_gaps() or synthesize() found."""
        return list(self._gaps)

    def abstractions(self) -> List[HybridAbstraction]:
        """What the last generate_abstractions() or synthesize() kept."""
        return list(self._abstractions)

    def snapshots(self) -> List[SynthesisSnapshot]:
        """The snapshots kept, oldest first: the newest max_snapshots."""
        return list(self._snapshots)

    def status(self) -> SynthesizerStatus:
        """The counts."""
        return SynthesizerStatus(
            domains=len(self._domains),
            isomorphisms=len(self._isomorphisms),
            gaps=len(self._gaps),
            abstractions=len(self._abstractions),
            snapshots=len(self._snapshots),
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to an event: 'domain:added', 'domain:removed', 'isomorphism:found',
        'gap:identified', 'abstraction:generated' or 'synthesis:complete'. Returns the unsubscribe."""
        if event not in self._handlers:
            self._handlers[event] = []
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)  # noqa: E731
        self._handlers[event].append(entry)

        def unsubscribe() -> None:
            try:
                self._handlers[event].remove(entry)
            except (ValueError, KeyError):
                pass
        return unsubscribe

    def destroy(self) -> None:
        """Forget the domains, what was found, the snapshots and the listeners."""
        self._domains = {}
        self._isomorphisms = []
        self._gaps = []
        self._abstractions = []
        self._snapshots = []
        self._handlers = {}


# -- Factory function --------------------------------------------------------

def synthesizer(config: Optional[SynthesizerConfig] = None) -> Synthesizer:
    """Create a synthesizer instance."""
    return Synthesizer(config)


__all__ = [
    'synthesizer',
    'analyze',
    'Synthesizer',
    'SynthesizerConfig',
    'SynthesizerStatus',
    'Domain',
    'Primitive',
    'Relationship',
    'PrimitiveMapping',
    'Isomorphism',
    'SynthesisGap',
    'HybridAbstraction',
    'SynthesisSnapshot',
]
