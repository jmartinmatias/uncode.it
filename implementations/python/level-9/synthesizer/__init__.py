"""
synthesizer -- Level 9 Primitive

Trans-domain creation engine. Takes domains (each with primitives and
relationships), finds structural isomorphisms between domain pairs,
identifies gaps, and generates novel hybrid abstractions with
novelty/utility/feasibility scores.

Composes from L8: observer (cross-ecosystem analysis),
                  discoverer (gap detection)
Composes from L6: evolver (abstraction evolution)
Composes from L4: event-bus (synthesis events)
Composes from L2: matcher (structural matching)
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from enum import Enum
from functools import reduce
from typing import Any, Callable, Dict, FrozenSet, List, Optional, Set, Tuple


# -- Types -------------------------------------------------------------------

class IsomorphismKind(Enum):
    """Classification of structural isomorphism."""
    EXACT = 'exact'
    PARTIAL = 'partial'
    ANALOGICAL = 'analogical'


class GapKind(Enum):
    """Classification of a synthesis gap."""
    MISSING_PRIMITIVE = 'missing-primitive'
    MISSING_RELATIONSHIP = 'missing-relationship'
    STRUCTURAL_ASYMMETRY = 'structural-asymmetry'


class AbstractionQuality(Enum):
    """Quality tier of a generated abstraction."""
    HIGH = 'high'
    MEDIUM = 'medium'
    LOW = 'low'


@dataclass(frozen=True, slots=True)
class Primitive:
    """A primitive within a domain."""
    name: str
    tags: Tuple[str, ...] = ()
    properties: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Relationship:
    """A relationship between two primitives in a domain."""
    source: str
    target: str
    kind: str = 'composes'


@dataclass(frozen=True, slots=True)
class Domain:
    """A domain containing primitives and relationships."""
    name: str
    primitives: Tuple[Primitive, ...] = ()
    relationships: Tuple[Relationship, ...] = ()


@dataclass(frozen=True, slots=True)
class PrimitiveMapping:
    """A mapping between primitives in two domains."""
    source_domain: str
    target_domain: str
    source_primitive: str
    target_primitive: str
    similarity: float = 0.0


@dataclass(frozen=True, slots=True)
class Isomorphism:
    """A structural isomorphism between two domains."""
    kind: IsomorphismKind
    domain_a: str
    domain_b: str
    mappings: Tuple[PrimitiveMapping, ...] = ()
    strength: float = 0.0
    description: str = ''


@dataclass(frozen=True, slots=True)
class SynthesisGap:
    """A gap discovered during cross-domain analysis."""
    kind: GapKind
    domain: str
    description: str
    related_primitives: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class HybridAbstraction:
    """A novel hybrid abstraction generated from cross-domain synthesis."""
    name: str
    source_domains: Tuple[str, ...]
    source_primitives: Tuple[str, ...]
    description: str
    novelty: float = 0.0
    utility: float = 0.0
    feasibility: float = 0.0
    quality: AbstractionQuality = AbstractionQuality.MEDIUM


@dataclass
class SynthesizerStatus:
    """Current status of the synthesizer."""
    domains_loaded: int = 0
    isomorphisms_found: int = 0
    gaps_detected: int = 0
    abstractions_generated: int = 0


@dataclass
class SynthesizerConfig:
    """Configuration for the synthesizer."""
    min_similarity: float = 0.3
    min_novelty: float = 0.2
    min_utility: float = 0.2
    min_feasibility: float = 0.2
    high_quality_threshold: float = 0.7
    low_quality_threshold: float = 0.4


# -- Helpers -----------------------------------------------------------------

def _tag_similarity(a: Tuple[str, ...], b: Tuple[str, ...]) -> float:
    """Compute Jaccard similarity between two tag tuples."""
    set_a = frozenset(a)
    set_b = frozenset(b)
    if not set_a and not set_b:
        return 1.0
    union = set_a | set_b
    if not union:
        return 0.0
    return len(set_a & set_b) / len(union)


def _relationship_set(domain: Domain) -> FrozenSet[Tuple[str, str, str]]:
    """Extract relationship triples from a domain."""
    return frozenset(
        (r.source, r.target, r.kind) for r in domain.relationships
    )


def _adjacency(domain: Domain) -> Dict[str, Set[str]]:
    """Build adjacency set: primitive -> set of connected primitives."""
    adj: Dict[str, Set[str]] = {}
    for p in domain.primitives:
        adj.setdefault(p.name, set())
    for r in domain.relationships:
        adj.setdefault(r.source, set()).add(r.target)
        adj.setdefault(r.target, set()).add(r.source)
    return adj


def _classify_quality(
    score: float,
    config: SynthesizerConfig,
) -> AbstractionQuality:
    """Classify an abstraction's quality tier from its composite score."""
    if score >= config.high_quality_threshold:
        return AbstractionQuality.HIGH
    if score >= config.low_quality_threshold:
        return AbstractionQuality.MEDIUM
    return AbstractionQuality.LOW


# -- Synthesizer -------------------------------------------------------------

class Synthesizer:
    """Level 9 trans-domain creation engine.

    Takes domains, finds structural isomorphisms, identifies gaps, and
    generates novel hybrid abstractions with quality scores.

    Usage::

        syn = Synthesizer()
        syn.add_domain(domain_a)
        syn.add_domain(domain_b)
        isos = syn.find_isomorphisms()
        gaps = syn.identify_gaps()
        abstractions = syn.generate_abstractions()
    """

    __slots__ = (
        '_config', '_domains', '_isomorphisms', '_gaps',
        '_abstractions', '_handlers',
    )

    def __init__(self, config: Optional[SynthesizerConfig] = None) -> None:
        self._config: SynthesizerConfig = config or SynthesizerConfig()
        self._domains: Dict[str, Domain] = {}
        self._isomorphisms: List[Isomorphism] = []
        self._gaps: List[SynthesisGap] = []
        self._abstractions: List[HybridAbstraction] = []
        self._handlers: Dict[str, List[Callable[..., Any]]] = {}

    # -- Event emission ------------------------------------------------------

    def _emit(self, event: str, data: Dict[str, Any]) -> None:
        """Dispatch an event to all registered handlers."""
        # A listener that fails does not stop the others or the call that emitted, as in the emitter
        # (level 2) and in Go; and the list is copied, so a listener that unsubscribes does not make
        # the next one skipped. Until 29 Nov 2026 the error came out of the call, after its work was done.
        for fn in list(self._handlers.get(event, [])):
            try:
                fn(data)
            except Exception as exc:
                logging.getLogger(__name__).warning("Error in event listener for '%s': %s", event, exc)

    # -- Domain management ---------------------------------------------------

    def add_domain(self, domain: Domain) -> Domain:
        """Register a domain for synthesis.

        Args:
            domain: The domain to add.

        Returns:
            The registered domain.

        Raises:
            ValueError: If domain name is empty.
        """
        if not domain.name or not domain.name.strip():
            raise ValueError('Domain name must not be empty')

        self._domains[domain.name] = domain
        self._emit('domain:added', {
            'name': domain.name,
            'primitives': len(domain.primitives),
            'relationships': len(domain.relationships),
        })
        return domain

    def remove_domain(self, name: str) -> bool:
        """Remove a domain from synthesis.

        Args:
            name: Domain identifier.

        Returns:
            True if removed, False if not found.
        """
        if name in self._domains:
            del self._domains[name]
            self._emit('domain:removed', {'name': name})
            return True
        return False

    def domain_names(self) -> List[str]:
        """Return names of all registered domains."""
        return list(self._domains.keys())

    # -- Isomorphism detection -----------------------------------------------

    def find_isomorphisms(self) -> List[Isomorphism]:
        """Find structural isomorphisms between all domain pairs.

        Compares primitive tags and relationship structures to detect
        exact, partial, and analogical isomorphisms.

        Returns:
            List of detected isomorphisms.
        """
        isos: List[Isomorphism] = []
        names = sorted(self._domains.keys())

        for i, name_a in enumerate(names):
            for name_b in names[i + 1:]:
                domain_a = self._domains[name_a]
                domain_b = self._domains[name_b]
                iso = self._compare_domains(domain_a, domain_b)
                if iso is not None:
                    isos.append(iso)
                    self._emit('isomorphism:found', {
                        'domain_a': name_a,
                        'domain_b': name_b,
                        'kind': iso.kind.value,
                        'strength': iso.strength,
                    })

        isos.sort(key=lambda x: x.strength, reverse=True)
        self._isomorphisms = isos
        return list(isos)

    def _compare_domains(
        self,
        domain_a: Domain,
        domain_b: Domain,
    ) -> Optional[Isomorphism]:
        """Compare two domains and return an isomorphism if found."""
        mappings = self._find_primitive_mappings(domain_a, domain_b)
        if not mappings:
            return None

        avg_sim = reduce(
            lambda acc, m: acc + m.similarity, mappings, 0.0,
        ) / len(mappings)

        if avg_sim < self._config.min_similarity:
            return None

        # Classify the isomorphism
        rel_a = _relationship_set(domain_a)
        rel_b = _relationship_set(domain_b)
        mapping_dict = {m.source_primitive: m.target_primitive for m in mappings}

        mapped_rels = 0
        for src, tgt, kind in rel_a:
            if src in mapping_dict and tgt in mapping_dict:
                mapped_src = mapping_dict[src]
                mapped_tgt = mapping_dict[tgt]
                if (mapped_src, mapped_tgt, kind) in rel_b:
                    mapped_rels += 1

        total_rels = max(len(rel_a), 1)
        rel_ratio = mapped_rels / total_rels

        if rel_ratio >= 0.8 and avg_sim >= 0.8:
            kind = IsomorphismKind.EXACT
        elif rel_ratio >= 0.4 or avg_sim >= 0.5:
            kind = IsomorphismKind.PARTIAL
        else:
            kind = IsomorphismKind.ANALOGICAL

        strength = (avg_sim + rel_ratio) / 2.0

        return Isomorphism(
            kind=kind,
            domain_a=domain_a.name,
            domain_b=domain_b.name,
            mappings=tuple(mappings),
            strength=round(strength, 3),
            description=(
                f'{kind.value} isomorphism between '
                f'{domain_a.name} and {domain_b.name} '
                f'(strength={strength:.2f})'
            ),
        )

    def _find_primitive_mappings(
        self,
        domain_a: Domain,
        domain_b: Domain,
    ) -> List[PrimitiveMapping]:
        """Find best-match primitive mappings between two domains."""
        mappings: List[PrimitiveMapping] = []
        used_b: Set[str] = set()

        adj_a = _adjacency(domain_a)
        adj_b = _adjacency(domain_b)

        for prim_a in domain_a.primitives:
            best_sim = 0.0
            best_prim: Optional[Primitive] = None

            for prim_b in domain_b.primitives:
                if prim_b.name in used_b:
                    continue
                tag_sim = _tag_similarity(prim_a.tags, prim_b.tags)
                prop_sim = _tag_similarity(prim_a.properties, prim_b.properties)
                deg_a = len(adj_a.get(prim_a.name, set()))
                deg_b = len(adj_b.get(prim_b.name, set()))
                deg_sim = 1.0 - abs(deg_a - deg_b) / max(deg_a + deg_b, 1)
                sim = (tag_sim * 0.4 + prop_sim * 0.3 + deg_sim * 0.3)

                if sim > best_sim:
                    best_sim = sim
                    best_prim = prim_b

            if best_prim is not None and best_sim >= self._config.min_similarity:
                used_b.add(best_prim.name)
                mappings.append(PrimitiveMapping(
                    source_domain=domain_a.name,
                    target_domain=domain_b.name,
                    source_primitive=prim_a.name,
                    target_primitive=best_prim.name,
                    similarity=round(best_sim, 3),
                ))

        return mappings

    # -- Gap identification --------------------------------------------------

    def identify_gaps(self) -> List[SynthesisGap]:
        """Identify gaps by comparing domain structures.

        Finds primitives without cross-domain mappings, missing
        relationships, and structural asymmetries.

        Returns:
            List of detected gaps.
        """
        gaps: List[SynthesisGap] = []

        # Collect all mapped primitives
        mapped_sources: Set[str] = set()
        mapped_targets: Set[str] = set()
        for iso in self._isomorphisms:
            for m in iso.mappings:
                mapped_sources.add(f'{m.source_domain}:{m.source_primitive}')
                mapped_targets.add(f'{m.target_domain}:{m.target_primitive}')
        all_mapped = mapped_sources | mapped_targets

        for domain in self._domains.values():
            for prim in domain.primitives:
                key = f'{domain.name}:{prim.name}'
                if key not in all_mapped and len(self._domains) > 1:
                    gaps.append(SynthesisGap(
                        kind=GapKind.MISSING_PRIMITIVE,
                        domain=domain.name,
                        description=(
                            f'{prim.name} in {domain.name} has no '
                            f'cross-domain counterpart'
                        ),
                        related_primitives=(prim.name,),
                    ))

            # Check for relationship asymmetries
            adj = _adjacency(domain)
            for prim in domain.primitives:
                neighbors = adj.get(prim.name, set())
                for neighbor in neighbors:
                    key_prim = f'{domain.name}:{prim.name}'
                    key_neighbor = f'{domain.name}:{neighbor}'
                    if key_prim in all_mapped and key_neighbor not in all_mapped:
                        gaps.append(SynthesisGap(
                            kind=GapKind.STRUCTURAL_ASYMMETRY,
                            domain=domain.name,
                            description=(
                                f'{prim.name} is mapped but its neighbor '
                                f'{neighbor} is not'
                            ),
                            related_primitives=(prim.name, neighbor),
                        ))

        for gap in gaps:
            self._emit('gap:detected', {
                'kind': gap.kind.value,
                'domain': gap.domain,
                'description': gap.description,
            })

        self._gaps = gaps
        return list(gaps)

    # -- Abstraction generation ----------------------------------------------

    def generate_abstractions(self) -> List[HybridAbstraction]:
        """Generate novel hybrid abstractions from isomorphisms and gaps.

        Combines primitives from different domains to create new
        abstractions with novelty, utility, and feasibility scores.

        Returns:
            List of generated hybrid abstractions.
        """
        abstractions: List[HybridAbstraction] = []

        # Generate from isomorphisms
        for iso in self._isomorphisms:
            for mapping in iso.mappings:
                abstraction = self._abstraction_from_mapping(mapping, iso)
                if abstraction is not None:
                    abstractions.append(abstraction)

        # Generate from gaps
        for gap in self._gaps:
            abstraction = self._abstraction_from_gap(gap)
            if abstraction is not None:
                abstractions.append(abstraction)

        for ab in abstractions:
            self._emit('abstraction:generated', {
                'name': ab.name,
                'novelty': ab.novelty,
                'utility': ab.utility,
                'feasibility': ab.feasibility,
                'quality': ab.quality.value,
            })

        self._abstractions.extend(abstractions)
        return list(abstractions)

    def _abstraction_from_mapping(
        self,
        mapping: PrimitiveMapping,
        iso: Isomorphism,
    ) -> Optional[HybridAbstraction]:
        """Create a hybrid abstraction from a primitive mapping."""
        novelty = 1.0 - mapping.similarity
        utility = iso.strength
        feasibility = mapping.similarity

        composite = (novelty + utility + feasibility) / 3.0
        quality = _classify_quality(composite, self._config)

        if (novelty < self._config.min_novelty
                or utility < self._config.min_utility
                or feasibility < self._config.min_feasibility):
            return None

        name = f'{mapping.source_primitive}-{mapping.target_primitive}-hybrid'
        return HybridAbstraction(
            name=name,
            source_domains=(mapping.source_domain, mapping.target_domain),
            source_primitives=(
                mapping.source_primitive,
                mapping.target_primitive,
            ),
            description=(
                f'Hybrid of {mapping.source_primitive} '
                f'({mapping.source_domain}) and '
                f'{mapping.target_primitive} '
                f'({mapping.target_domain})'
            ),
            novelty=round(novelty, 3),
            utility=round(utility, 3),
            feasibility=round(feasibility, 3),
            quality=quality,
        )

    def _abstraction_from_gap(
        self,
        gap: SynthesisGap,
    ) -> Optional[HybridAbstraction]:
        """Create a hybrid abstraction to fill a gap."""
        if not gap.related_primitives:
            return None

        # Gaps suggest high novelty
        novelty = 0.8
        utility = 0.6
        feasibility = 0.5

        composite = (novelty + utility + feasibility) / 3.0
        quality = _classify_quality(composite, self._config)

        base_name = gap.related_primitives[0]
        name = f'{base_name}-gap-fill'

        return HybridAbstraction(
            name=name,
            source_domains=(gap.domain,),
            source_primitives=gap.related_primitives,
            description=f'Gap-filling abstraction for: {gap.description}',
            novelty=novelty,
            utility=utility,
            feasibility=feasibility,
            quality=quality,
        )

    # -- Queries -------------------------------------------------------------

    def isomorphisms(self) -> List[Isomorphism]:
        """Return all detected isomorphisms."""
        return list(self._isomorphisms)

    def gaps(self) -> List[SynthesisGap]:
        """Return all detected gaps."""
        return list(self._gaps)

    def abstractions(
        self,
        min_quality: Optional[AbstractionQuality] = None,
    ) -> List[HybridAbstraction]:
        """Return generated abstractions, optionally filtered by quality.

        Args:
            min_quality: If provided, only return abstractions at or above
                this quality tier (HIGH > MEDIUM > LOW).

        Returns:
            List of matching abstractions.
        """
        if min_quality is None:
            return list(self._abstractions)

        quality_order = {
            AbstractionQuality.LOW: 0,
            AbstractionQuality.MEDIUM: 1,
            AbstractionQuality.HIGH: 2,
        }
        min_rank = quality_order[min_quality]
        return [
            a for a in self._abstractions
            if quality_order[a.quality] >= min_rank
        ]

    def status(self) -> SynthesizerStatus:
        """Return current synthesizer status."""
        return SynthesizerStatus(
            domains_loaded=len(self._domains),
            isomorphisms_found=len(self._isomorphisms),
            gaps_detected=len(self._gaps),
            abstractions_generated=len(self._abstractions),
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to a synthesizer event.

        Args:
            event: Event name (e.g. 'isomorphism:found', 'gap:detected').
            fn: Callback function.

        Returns:
            Unsubscribe function.
        """
        if event not in self._handlers:
            self._handlers[event] = []
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=fn, **kw: _f(*a, **kw)
        self._handlers[event].append(entry)

        def unsubscribe() -> None:
            try:
                self._handlers[event].remove(entry)
            except (ValueError, KeyError):
                pass
        return unsubscribe


# -- Factory function --------------------------------------------------------

def synthesizer(config: Optional[SynthesizerConfig] = None) -> Synthesizer:
    """Create a synthesizer instance."""
    return Synthesizer(config)


__all__ = [
    'synthesizer',
    'Synthesizer',
    'SynthesizerConfig',
    'SynthesizerStatus',
    'Domain',
    'Primitive',
    'Relationship',
    'PrimitiveMapping',
    'Isomorphism',
    'IsomorphismKind',
    'SynthesisGap',
    'GapKind',
    'HybridAbstraction',
    'AbstractionQuality',
]
