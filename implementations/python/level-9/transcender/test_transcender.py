"""Tests for transcender -- Level 9 Primitive."""

from __future__ import annotations

import importlib.util
import os
import sys

import pytest

# -- Load module under test --------------------------------------------------

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_mod = _load_module('test_l9_transcender', os.path.join(_here, '__init__.py'))

Transcender = _mod.Transcender
TranscenderConfig = _mod.TranscenderConfig
TranscenderStatus = _mod.TranscenderStatus
DomainSpec = _mod.DomainSpec
AnalyzedConcept = _mod.AnalyzedConcept
ConceptKind = _mod.ConceptKind
Layer = _mod.Layer
LayerRole = _mod.LayerRole
PrimitiveMapping = _mod.PrimitiveMapping
MappingConfidence = _mod.MappingConfidence
ExistingPrimitive = _mod.ExistingPrimitive
GeneratedSpec = _mod.GeneratedSpec
transcender_fn = _mod.transcender


# -- Helpers -----------------------------------------------------------------

def _sample_spec():
    return DomainSpec(
        name='ecommerce',
        description='An e-commerce platform',
        concepts=('product-entity', 'cart-process', 'payment-process',
                  'inventory-store', 'shipping-process', 'order-validation'),
        relationships=(
            ('cart-process', 'product-entity'),
            ('payment-process', 'cart-process'),
            ('shipping-process', 'order-validation'),
            ('inventory-store', 'product-entity'),
        ),
        constraints=(
            'product-entity must have a price',
            'order-validation must check inventory',
        ),
    )


def _sample_primitives():
    return [
        ExistingPrimitive('store', level=3, tags=('data', 'state'), capabilities=('store', 'retrieve')),
        ExistingPrimitive('pipeline', level=3, tags=('process', 'flow'), capabilities=('transform', 'chain')),
        ExistingPrimitive('validator', level=2, tags=('check', 'validation'), capabilities=('validate',)),
        ExistingPrimitive('router', level=4, tags=('route', 'dispatch'), capabilities=('route',)),
        ExistingPrimitive('queue', level=3, tags=('process', 'async'), capabilities=('enqueue', 'dequeue')),
    ]


# -- Tests -------------------------------------------------------------------

class TestTranscenderBasic:
    def test_factory_function(self):
        trans = transcender_fn()
        assert isinstance(trans, Transcender)

    def test_initial_status(self):
        trans = Transcender()
        s = trans.status()
        assert isinstance(s, TranscenderStatus)
        assert s.domains_analyzed == 0
        assert s.specs_generated == 0

    def test_register_primitives(self):
        trans = Transcender()
        count = trans.register_primitives(_sample_primitives())
        assert count == 5


class TestAnalysis:
    def test_analyze_domain(self):
        trans = Transcender()
        concepts = trans.analyze(_sample_spec())
        assert len(concepts) == 6

    def test_concept_classification(self):
        trans = Transcender()
        concepts = trans.analyze(_sample_spec())
        by_name = {c.name: c for c in concepts}
        assert by_name['product-entity'].kind == ConceptKind.ENTITY
        assert by_name['cart-process'].kind == ConceptKind.PROCESS

    def test_concept_connections(self):
        trans = Transcender()
        concepts = trans.analyze(_sample_spec())
        by_name = {c.name: c for c in concepts}
        # cart-process connects to product-entity and payment-process
        assert 'product-entity' in by_name['cart-process'].connections

    def test_concept_properties_from_constraints(self):
        trans = Transcender()
        concepts = trans.analyze(_sample_spec())
        by_name = {c.name: c for c in concepts}
        # 'product-entity must have a price' should attach to product-entity
        assert len(by_name['product-entity'].properties) >= 1

    def test_analyze_emits_event(self):
        events = []
        trans = Transcender()
        trans.on('analysis:completed', lambda e: events.append(e))
        trans.analyze(_sample_spec())
        assert len(events) == 1
        assert events[0]['domain'] == 'ecommerce'

    def test_analyze_empty_name_raises(self):
        trans = Transcender()
        with pytest.raises(ValueError):
            trans.analyze(DomainSpec(name=''))


class TestDecomposition:
    def test_decompose_into_layers(self):
        trans = Transcender()
        concepts = trans.analyze(_sample_spec())
        layers = trans.decompose('ecommerce', concepts)
        assert len(layers) > 0

    def test_layers_have_roles(self):
        trans = Transcender()
        trans.analyze(_sample_spec())
        layers = trans.decompose('ecommerce')
        roles = {l.role for l in layers}
        assert LayerRole.FOUNDATION in roles

    def test_all_concepts_in_layers(self):
        trans = Transcender()
        trans.analyze(_sample_spec())
        layers = trans.decompose('ecommerce')
        layer_concepts = []
        for l in layers:
            layer_concepts.extend(l.concepts)
        assert len(layer_concepts) == 6

    def test_decompose_emits_event(self):
        events = []
        trans = Transcender()
        trans.on('decomposition:completed', lambda e: events.append(e))
        trans.analyze(_sample_spec())
        trans.decompose('ecommerce')
        assert len(events) == 1

    def test_decompose_no_concepts_raises(self):
        trans = Transcender()
        with pytest.raises(ValueError):
            trans.decompose('nonexistent')


class TestPrimitiveMapping:
    def test_maps_concepts_to_primitives(self):
        trans = Transcender()
        trans.register_primitives(_sample_primitives())
        trans.analyze(_sample_spec())
        mappings = trans.map_primitives('ecommerce')
        assert len(mappings) == 6

    def test_mapping_confidence(self):
        trans = Transcender()
        trans.register_primitives(_sample_primitives())
        trans.analyze(_sample_spec())
        mappings = trans.map_primitives('ecommerce')
        by_concept = {m.concept: m for m in mappings}
        # 'order-validation' should map to 'validator' with some confidence
        assert by_concept['order-validation'].confidence != MappingConfidence.UNMAPPED

    def test_unmapped_without_primitives(self):
        trans = Transcender()
        # No primitives registered
        trans.analyze(_sample_spec())
        mappings = trans.map_primitives('ecommerce')
        all_unmapped = all(m.confidence == MappingConfidence.UNMAPPED for m in mappings)
        assert all_unmapped

    def test_mapping_emits_event(self):
        events = []
        trans = Transcender()
        trans.on('mapping:completed', lambda e: events.append(e))
        trans.register_primitives(_sample_primitives())
        trans.analyze(_sample_spec())
        trans.map_primitives('ecommerce')
        assert len(events) == 1

    def test_mapping_no_concepts_raises(self):
        trans = Transcender()
        with pytest.raises(ValueError):
            trans.map_primitives('nonexistent')


class TestSpecGeneration:
    def test_generate_spec(self):
        trans = Transcender()
        trans.register_primitives(_sample_primitives())
        spec = _sample_spec()
        trans.analyze(spec)
        trans.decompose('ecommerce')
        trans.map_primitives('ecommerce')
        generated = trans.generate_spec(spec)
        assert generated.domain == 'ecommerce'
        assert generated.completeness > 0

    def test_spec_has_layers(self):
        trans = Transcender()
        trans.register_primitives(_sample_primitives())
        spec = _sample_spec()
        trans.analyze(spec)
        trans.decompose('ecommerce')
        trans.map_primitives('ecommerce')
        generated = trans.generate_spec(spec)
        assert len(generated.layers) > 0

    def test_spec_tracks_unmapped(self):
        trans = Transcender()
        # No primitives - everything unmapped
        spec = _sample_spec()
        trans.analyze(spec)
        trans.decompose('ecommerce')
        trans.map_primitives('ecommerce')
        generated = trans.generate_spec(spec)
        assert len(generated.unmapped_concepts) == 6
        assert generated.completeness == 0.0

    def test_spec_emits_event(self):
        events = []
        trans = Transcender()
        trans.on('spec:generated', lambda e: events.append(e))
        spec = _sample_spec()
        trans.analyze(spec)
        trans.generate_spec(spec)
        assert len(events) == 1

    def test_spec_empty_name_raises(self):
        trans = Transcender()
        with pytest.raises(ValueError):
            trans.generate_spec(DomainSpec(name=''))


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        trans = Transcender()
        unsub = trans.on('analysis:completed', lambda e: events.append(1))
        trans.analyze(_sample_spec())
        unsub()
        trans.analyze(DomainSpec(name='other', concepts=('a',)))
        assert len(events) == 1
