"""
transcender -- Level 9 Primitive

Cross-domain application engine. Takes a domain spec, analyzes it into
concepts and relationships, decomposes into a layered hierarchy, maps
to existing primitives, and generates domain-specific specs.

Composes from L8: observer (pattern recognition), discoverer (gap filling)
Composes from L7: registry (primitive catalog)
Composes from L6: factory (spec generation)
Composes from L4: event-bus (transcendence events)
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from enum import Enum
from functools import reduce
from typing import Any, Callable, Dict, List, Optional, Set, Tuple


# -- Types -------------------------------------------------------------------

class ConceptKind(Enum):
    """Classification of a domain concept."""
    ENTITY = 'entity'
    PROCESS = 'process'
    CONSTRAINT = 'constraint'
    RELATIONSHIP = 'relationship'
    ATTRIBUTE = 'attribute'


class LayerRole(Enum):
    """Role of a layer in the hierarchy."""
    FOUNDATION = 'foundation'
    CORE = 'core'
    COMPOSITION = 'composition'
    APPLICATION = 'application'
    ORCHESTRATION = 'orchestration'


class MappingConfidence(Enum):
    """Confidence level of a primitive mapping."""
    HIGH = 'high'
    MEDIUM = 'medium'
    LOW = 'low'
    UNMAPPED = 'unmapped'


@dataclass(frozen=True, slots=True)
class DomainConcept:
    """A concept extracted from a domain spec."""
    name: str
    kind: ConceptKind
    description: str = ''
    properties: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class DomainRelationship:
    """A relationship between domain concepts."""
    source: str
    target: str
    kind: str = 'uses'
    strength: float = 1.0


@dataclass(frozen=True, slots=True)
class DomainSpec:
    """A domain specification to transcend into primitives."""
    name: str
    description: str = ''
    concepts: Tuple[str, ...] = ()
    relationships: Tuple[Tuple[str, str], ...] = ()
    constraints: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class AnalyzedConcept:
    """A concept after analysis with kind and relationships."""
    name: str
    kind: ConceptKind
    connections: Tuple[str, ...] = ()
    properties: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class Layer:
    """A layer in the decomposed hierarchy."""
    level: int
    role: LayerRole
    concepts: Tuple[str, ...] = ()
    description: str = ''


@dataclass(frozen=True, slots=True)
class PrimitiveMapping:
    """Mapping from a domain concept to an existing primitive."""
    concept: str
    primitive: str
    confidence: MappingConfidence
    rationale: str = ''


@dataclass(frozen=True, slots=True)
class ExistingPrimitive:
    """An existing primitive available for mapping."""
    name: str
    level: int
    tags: Tuple[str, ...] = ()
    capabilities: Tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class GeneratedSpec:
    """A generated domain-specific specification."""
    name: str
    domain: str
    layers: Tuple[Layer, ...] = ()
    mappings: Tuple[PrimitiveMapping, ...] = ()
    unmapped_concepts: Tuple[str, ...] = ()
    completeness: float = 0.0
    generated_at: float = 0.0


@dataclass
class TranscenderStatus:
    """Current status of the transcender."""
    domains_analyzed: int = 0
    concepts_extracted: int = 0
    layers_created: int = 0
    mappings_found: int = 0
    specs_generated: int = 0


@dataclass
class TranscenderConfig:
    """Configuration for the transcender."""
    max_layers: int = 5
    min_mapping_confidence: str = 'low'  # 'high', 'medium', 'low'
    auto_fill_gaps: bool = True


# -- Helpers -----------------------------------------------------------------

_CONCEPT_KEYWORDS: Dict[ConceptKind, Tuple[str, ...]] = {
    ConceptKind.ENTITY: ('data', 'model', 'record', 'object', 'entity', 'item', 'store'),
    ConceptKind.PROCESS: ('process', 'transform', 'compute', 'run', 'execute', 'flow', 'pipeline'),
    ConceptKind.CONSTRAINT: ('rule', 'constraint', 'validation', 'check', 'limit', 'guard'),
    ConceptKind.RELATIONSHIP: ('link', 'connect', 'relation', 'map', 'bind', 'route'),
    ConceptKind.ATTRIBUTE: ('property', 'field', 'attribute', 'tag', 'label', 'meta'),
}

_LAYER_ROLES = (
    LayerRole.FOUNDATION,
    LayerRole.CORE,
    LayerRole.COMPOSITION,
    LayerRole.APPLICATION,
    LayerRole.ORCHESTRATION,
)

_CONFIDENCE_ORDER = {
    MappingConfidence.UNMAPPED: 0,
    MappingConfidence.LOW: 1,
    MappingConfidence.MEDIUM: 2,
    MappingConfidence.HIGH: 3,
}

_MIN_CONFIDENCE_MAP = {
    'high': MappingConfidence.HIGH,
    'medium': MappingConfidence.MEDIUM,
    'low': MappingConfidence.LOW,
}


def _classify_concept(name: str) -> ConceptKind:
    """Classify a concept name into a kind based on keywords."""
    lower = name.lower()
    for kind, keywords in _CONCEPT_KEYWORDS.items():
        for kw in keywords:
            if kw in lower:
                return kind
    return ConceptKind.ENTITY


def _concept_primitive_similarity(
    concept: str,
    primitive: ExistingPrimitive,
) -> float:
    """Compute similarity between a concept name and a primitive."""
    concept_lower = concept.lower()
    prim_lower = primitive.name.lower()

    # Exact match
    if concept_lower == prim_lower:
        return 1.0

    # Substring match
    if concept_lower in prim_lower or prim_lower in concept_lower:
        return 0.7

    # Tag/capability overlap
    concept_tokens = set(concept_lower.replace('-', ' ').replace('_', ' ').split())
    prim_tokens = set(prim_lower.replace('-', ' ').replace('_', ' ').split())
    tag_tokens = {t.lower() for t in primitive.tags}
    cap_tokens = {c.lower() for c in primitive.capabilities}
    all_prim_tokens = prim_tokens | tag_tokens | cap_tokens

    if not concept_tokens or not all_prim_tokens:
        return 0.0

    overlap = concept_tokens & all_prim_tokens
    union = concept_tokens | all_prim_tokens
    return len(overlap) / len(union) if union else 0.0


def _confidence_from_score(score: float) -> MappingConfidence:
    """Convert a similarity score to a confidence level."""
    if score >= 0.7:
        return MappingConfidence.HIGH
    if score >= 0.4:
        return MappingConfidence.MEDIUM
    if score > 0.0:
        return MappingConfidence.LOW
    return MappingConfidence.UNMAPPED


# -- Transcender -------------------------------------------------------------

class Transcender:
    """Level 9 cross-domain application engine.

    Takes a domain spec, analyzes concepts, decomposes into layers,
    maps to existing primitives, and generates domain-specific specs.

    Usage::

        trans = Transcender()
        trans.register_primitives(existing_primitives)
        analysis = trans.analyze(domain_spec)
        layers = trans.decompose(analysis)
        mappings = trans.map_primitives(analysis)
        spec = trans.generate_spec(domain_spec, layers, mappings)
    """

    __slots__ = (
        '_config', '_primitives', '_analyses', '_decompositions',
        '_all_mappings', '_specs', '_handlers',
    )

    def __init__(self, config: Optional[TranscenderConfig] = None) -> None:
        self._config: TranscenderConfig = config or TranscenderConfig()
        self._primitives: List[ExistingPrimitive] = []
        self._analyses: Dict[str, List[AnalyzedConcept]] = {}
        self._decompositions: Dict[str, List[Layer]] = {}
        self._all_mappings: Dict[str, List[PrimitiveMapping]] = {}
        self._specs: List[GeneratedSpec] = []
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

    # -- Primitive registration ----------------------------------------------

    def register_primitives(
        self,
        primitives: List[ExistingPrimitive],
    ) -> int:
        """Register existing primitives available for mapping.

        Args:
            primitives: List of existing primitives.

        Returns:
            Total number of registered primitives.
        """
        self._primitives.extend(primitives)
        self._emit('primitives:registered', {'count': len(primitives)})
        return len(self._primitives)

    def clear_primitives(self) -> None:
        """Clear all registered primitives."""
        self._primitives.clear()

    # -- Domain analysis -----------------------------------------------------

    def analyze(self, spec: DomainSpec) -> List[AnalyzedConcept]:
        """Analyze a domain spec into typed concepts with relationships.

        Args:
            spec: The domain specification to analyze.

        Returns:
            List of analyzed concepts.

        Raises:
            ValueError: If spec name is empty.
        """
        if not spec.name or not spec.name.strip():
            raise ValueError('Domain spec name must not be empty')

        # Build adjacency from spec relationships
        adj: Dict[str, Set[str]] = {}
        for concept in spec.concepts:
            adj.setdefault(concept, set())
        for src, tgt in spec.relationships:
            adj.setdefault(src, set()).add(tgt)
            adj.setdefault(tgt, set()).add(src)

        analyzed: List[AnalyzedConcept] = []
        for concept_name in spec.concepts:
            kind = _classify_concept(concept_name)
            connections = tuple(sorted(adj.get(concept_name, set())))

            # Derive properties from constraints that mention this concept
            props: List[str] = []
            for constraint in spec.constraints:
                if concept_name.lower() in constraint.lower():
                    props.append(constraint)

            analyzed.append(AnalyzedConcept(
                name=concept_name,
                kind=kind,
                connections=connections,
                properties=tuple(props),
            ))

        self._analyses[spec.name] = analyzed
        self._emit('analysis:completed', {
            'domain': spec.name,
            'concepts': len(analyzed),
        })
        return list(analyzed)

    # -- Hierarchy decomposition ---------------------------------------------

    def decompose(
        self,
        domain_name: str,
        concepts: Optional[List[AnalyzedConcept]] = None,
    ) -> List[Layer]:
        """Decompose analyzed concepts into a layered hierarchy.

        Args:
            domain_name: Name of the domain.
            concepts: Concepts to decompose. Uses last analysis if not provided.

        Returns:
            List of layers from foundation to orchestration.

        Raises:
            ValueError: If no concepts available.
        """
        target = concepts if concepts is not None else self._analyses.get(domain_name)
        if not target:
            raise ValueError(f'No analyzed concepts for domain {domain_name}')

        # Sort concepts by connectivity (fewer connections = more foundational)
        sorted_concepts = sorted(target, key=lambda c: len(c.connections))

        # Distribute across layers
        max_layers = min(self._config.max_layers, len(_LAYER_ROLES))
        num_concepts = len(sorted_concepts)
        layers: List[Layer] = []

        if num_concepts == 0:
            return layers

        chunk_size = max(1, num_concepts // max_layers)
        for i in range(max_layers):
            start = i * chunk_size
            if i == max_layers - 1:
                end = num_concepts
            else:
                end = start + chunk_size

            if start >= num_concepts:
                break

            layer_concepts = tuple(c.name for c in sorted_concepts[start:end])
            role = _LAYER_ROLES[i] if i < len(_LAYER_ROLES) else LayerRole.APPLICATION

            layers.append(Layer(
                level=i,
                role=role,
                concepts=layer_concepts,
                description=f'{role.value} layer for {domain_name}',
            ))

        self._decompositions[domain_name] = layers
        self._emit('decomposition:completed', {
            'domain': domain_name,
            'layers': len(layers),
        })
        return list(layers)

    # -- Primitive mapping ---------------------------------------------------

    def map_primitives(
        self,
        domain_name: str,
        concepts: Optional[List[AnalyzedConcept]] = None,
    ) -> List[PrimitiveMapping]:
        """Map domain concepts to existing primitives.

        Args:
            domain_name: Name of the domain.
            concepts: Concepts to map. Uses last analysis if not provided.

        Returns:
            List of primitive mappings.

        Raises:
            ValueError: If no concepts available.
        """
        target = concepts if concepts is not None else self._analyses.get(domain_name)
        if not target:
            raise ValueError(f'No analyzed concepts for domain {domain_name}')

        min_conf = _MIN_CONFIDENCE_MAP.get(
            self._config.min_mapping_confidence,
            MappingConfidence.LOW,
        )
        min_rank = _CONFIDENCE_ORDER[min_conf]

        mappings: List[PrimitiveMapping] = []
        for concept in target:
            best_score = 0.0
            best_prim: Optional[ExistingPrimitive] = None

            for prim in self._primitives:
                score = _concept_primitive_similarity(concept.name, prim)
                if score > best_score:
                    best_score = score
                    best_prim = prim

            confidence = _confidence_from_score(best_score)

            if (best_prim is not None
                    and _CONFIDENCE_ORDER[confidence] >= min_rank):
                mappings.append(PrimitiveMapping(
                    concept=concept.name,
                    primitive=best_prim.name,
                    confidence=confidence,
                    rationale=(
                        f'{concept.name} maps to {best_prim.name} '
                        f'(score={best_score:.2f})'
                    ),
                ))
            else:
                mappings.append(PrimitiveMapping(
                    concept=concept.name,
                    primitive='',
                    confidence=MappingConfidence.UNMAPPED,
                    rationale=f'No suitable primitive found for {concept.name}',
                ))

        self._all_mappings[domain_name] = mappings
        self._emit('mapping:completed', {
            'domain': domain_name,
            'mapped': sum(1 for m in mappings
                          if m.confidence != MappingConfidence.UNMAPPED),
            'unmapped': sum(1 for m in mappings
                           if m.confidence == MappingConfidence.UNMAPPED),
        })
        return list(mappings)

    # -- Spec generation -----------------------------------------------------

    def generate_spec(
        self,
        spec: DomainSpec,
        layers: Optional[List[Layer]] = None,
        mappings: Optional[List[PrimitiveMapping]] = None,
    ) -> GeneratedSpec:
        """Generate a domain-specific specification.

        Combines analysis, decomposition, and mapping into a complete
        generated spec.

        Args:
            spec: Original domain spec.
            layers: Layer decomposition. Uses stored if not provided.
            mappings: Primitive mappings. Uses stored if not provided.

        Returns:
            The generated specification.

        Raises:
            ValueError: If spec name is empty.
        """
        if not spec.name or not spec.name.strip():
            raise ValueError('Spec name must not be empty')

        target_layers = layers or self._decompositions.get(spec.name, [])
        target_mappings = mappings or self._all_mappings.get(spec.name, [])

        unmapped = tuple(
            m.concept for m in target_mappings
            if m.confidence == MappingConfidence.UNMAPPED
        )
        total = len(target_mappings)
        mapped = total - len(unmapped)
        completeness = mapped / max(total, 1)

        generated = GeneratedSpec(
            name=f'{spec.name}-spec',
            domain=spec.name,
            layers=tuple(target_layers),
            mappings=tuple(target_mappings),
            unmapped_concepts=unmapped,
            completeness=round(completeness, 3),
            generated_at=time.monotonic(),
        )
        self._specs.append(generated)

        self._emit('spec:generated', {
            'name': generated.name,
            'domain': spec.name,
            'completeness': generated.completeness,
            'unmapped': len(unmapped),
        })
        return generated

    # -- Queries -------------------------------------------------------------

    def analyses(self) -> Dict[str, List[AnalyzedConcept]]:
        """Return all domain analyses."""
        return {k: list(v) for k, v in self._analyses.items()}

    def decompositions(self) -> Dict[str, List[Layer]]:
        """Return all decompositions."""
        return {k: list(v) for k, v in self._decompositions.items()}

    def mappings(self, domain_name: Optional[str] = None) -> List[PrimitiveMapping]:
        """Return mappings, optionally filtered by domain.

        Args:
            domain_name: If provided, only return mappings for this domain.

        Returns:
            List of primitive mappings.
        """
        if domain_name is not None:
            return list(self._all_mappings.get(domain_name, []))
        result: List[PrimitiveMapping] = []
        for ms in self._all_mappings.values():
            result.extend(ms)
        return result

    def specs(self) -> List[GeneratedSpec]:
        """Return all generated specs."""
        return list(self._specs)

    def status(self) -> TranscenderStatus:
        """Return current transcender status."""
        total_concepts = reduce(
            lambda acc, v: acc + len(v),
            self._analyses.values(),
            0,
        )
        total_layers = reduce(
            lambda acc, v: acc + len(v),
            self._decompositions.values(),
            0,
        )
        total_mappings = reduce(
            lambda acc, v: acc + len(v),
            self._all_mappings.values(),
            0,
        )
        return TranscenderStatus(
            domains_analyzed=len(self._analyses),
            concepts_extracted=total_concepts,
            layers_created=total_layers,
            mappings_found=total_mappings,
            specs_generated=len(self._specs),
        )

    # -- Events --------------------------------------------------------------

    def on(self, event: str, fn: Callable[..., Any]) -> Callable[[], None]:
        """Subscribe to a transcender event.

        Args:
            event: Event name (e.g. 'analysis:completed', 'spec:generated').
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
    'ConceptKind',
    'AnalyzedConcept',
    'Layer',
    'LayerRole',
    'PrimitiveMapping',
    'MappingConfidence',
    'ExistingPrimitive',
    'GeneratedSpec',
]
