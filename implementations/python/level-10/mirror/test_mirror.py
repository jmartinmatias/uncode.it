"""Tests for mirror -- Level 10 Primitive."""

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
_mod = _load_module('test_l10_mirror', os.path.join(_here, '__init__.py'))

Mirror = _mod.Mirror
MirrorConfig = _mod.MirrorConfig
MirrorStatus = _mod.MirrorStatus
Capability = _mod.Capability
CapabilityStatus = _mod.CapabilityStatus
Limitation = _mod.Limitation
Reflection = _mod.Reflection
ReflectionKind = _mod.ReflectionKind
ConfidenceLevel = _mod.ConfidenceLevel
SelfAssessment = _mod.SelfAssessment
StateSnapshot = _mod.StateSnapshot
mirror_fn = _mod.mirror


# -- Tests -------------------------------------------------------------------

class TestMirrorBasic:
    def test_factory_function(self):
        m = mirror_fn()
        assert isinstance(m, Mirror)

    def test_initial_status(self):
        m = Mirror()
        s = m.status()
        assert isinstance(s, MirrorStatus)
        assert s.capabilities_tracked == 0
        assert s.limitations_tracked == 0
        assert s.reflections_count == 0


class TestCapabilities:
    def test_register_capability(self):
        m = Mirror()
        cap = m.register_capability(Capability('parse', 'language'))
        assert cap.name == 'parse'
        assert m.status().capabilities_tracked == 1

    def test_register_empty_name_raises(self):
        m = Mirror()
        with pytest.raises(ValueError):
            m.register_capability(Capability('', 'language'))

    def test_register_emits_event(self):
        events = []
        m = Mirror()
        m.on('capability:registered', lambda e: events.append(e))
        m.register_capability(Capability('parse', 'language'))
        assert len(events) == 1
        assert events[0]['name'] == 'parse'

    def test_update_capability_status(self):
        m = Mirror()
        m.register_capability(Capability('parse', 'language'))
        updated = m.update_capability_status('parse', CapabilityStatus.DEGRADED, 0.7)
        assert updated.status == CapabilityStatus.DEGRADED
        assert updated.confidence == 0.7

    def test_update_unknown_raises(self):
        m = Mirror()
        with pytest.raises(KeyError):
            m.update_capability_status('nope', CapabilityStatus.DEGRADED)

    def test_degrade_capability(self):
        m = Mirror()
        m.register_capability(Capability('parse', 'language', confidence=0.9))
        degraded = m.degrade_capability('parse')
        assert degraded.status == CapabilityStatus.DEGRADED
        assert degraded.confidence < 0.9

    def test_restore_capability(self):
        m = Mirror()
        m.register_capability(Capability('parse', 'language', confidence=0.5))
        m.degrade_capability('parse')
        restored = m.restore_capability('parse')
        assert restored.status == CapabilityStatus.AVAILABLE

    def test_remove_capability(self):
        m = Mirror()
        m.register_capability(Capability('parse', 'language'))
        removed = m.remove_capability('parse')
        assert removed.name == 'parse'
        assert m.status().capabilities_tracked == 0

    def test_remove_unknown_raises(self):
        m = Mirror()
        with pytest.raises(KeyError):
            m.remove_capability('nope')

    def test_filter_by_domain(self):
        m = Mirror()
        m.register_capability(Capability('parse', 'language'))
        m.register_capability(Capability('render', 'ui'))
        assert len(m.capabilities(domain='language')) == 1

    def test_filter_by_status(self):
        m = Mirror()
        m.register_capability(Capability('parse', 'language'))
        m.register_capability(Capability('render', 'ui', status=CapabilityStatus.DEGRADED))
        assert len(m.capabilities(status=CapabilityStatus.AVAILABLE)) == 1


class TestLimitations:
    def test_register_limitation(self):
        m = Mirror()
        lim = m.register_limitation(Limitation('no-gpu', 'No GPU available'))
        assert lim.name == 'no-gpu'
        assert m.status().limitations_tracked == 1

    def test_register_empty_name_raises(self):
        m = Mirror()
        with pytest.raises(ValueError):
            m.register_limitation(Limitation('', 'desc'))

    def test_remove_limitation(self):
        m = Mirror()
        m.register_limitation(Limitation('no-gpu', 'No GPU'))
        removed = m.remove_limitation('no-gpu')
        assert removed.name == 'no-gpu'
        assert m.status().limitations_tracked == 0

    def test_remove_unknown_raises(self):
        m = Mirror()
        with pytest.raises(KeyError):
            m.remove_limitation('nope')


class TestReflections:
    def test_reflect(self):
        m = Mirror()
        ref = m.reflect(ReflectionKind.CAPABILITY, 'parse', 'Works well')
        assert ref.kind == ReflectionKind.CAPABILITY
        assert ref.subject == 'parse'
        assert m.status().reflections_count == 1

    def test_reflect_empty_subject_raises(self):
        m = Mirror()
        with pytest.raises(ValueError):
            m.reflect(ReflectionKind.CAPABILITY, '', 'obs')

    def test_reflect_emits_event(self):
        events = []
        m = Mirror()
        m.on('reflection:recorded', lambda e: events.append(e))
        m.reflect(ReflectionKind.BIAS, 'tendency', 'Optimism bias detected')
        assert len(events) == 1

    def test_filter_reflections_by_kind(self):
        m = Mirror()
        m.reflect(ReflectionKind.CAPABILITY, 'a', 'obs')
        m.reflect(ReflectionKind.BIAS, 'b', 'obs')
        assert len(m.reflections(kind=ReflectionKind.BIAS)) == 1

    def test_auto_reflect_on_low_confidence(self):
        m = Mirror(MirrorConfig(auto_reflect=True))
        m.register_capability(Capability('weak', 'test', confidence=0.2))
        refs = m.reflections(kind=ReflectionKind.CONFIDENCE)
        assert len(refs) >= 1

    def test_auto_reflect_on_unavailable(self):
        m = Mirror(MirrorConfig(auto_reflect=True))
        m.register_capability(Capability(
            'missing', 'test', status=CapabilityStatus.UNAVAILABLE,
        ))
        refs = m.reflections(kind=ReflectionKind.LIMITATION)
        assert len(refs) >= 1

    def test_max_history_trimming(self):
        m = Mirror(MirrorConfig(max_history=5, auto_reflect=False))
        for i in range(10):
            m.reflect(ReflectionKind.CAPABILITY, f's{i}', 'obs')
        assert len(m.reflections()) == 5


class TestAssessment:
    def test_assess_empty(self):
        m = Mirror()
        a = m.assess()
        assert isinstance(a, SelfAssessment)
        assert a.overall_confidence == 1.0

    def test_assess_with_capabilities(self):
        m = Mirror(MirrorConfig(auto_reflect=False))
        m.register_capability(Capability('a', 'd', confidence=0.8))
        m.register_capability(Capability('b', 'd', confidence=0.6))
        a = m.assess()
        assert a.capability_count == 2
        assert 0.6 < a.overall_confidence < 0.8

    def test_assess_detects_inconsistency(self):
        m = Mirror(MirrorConfig(auto_reflect=False))
        m.register_capability(Capability('shaky', 'test', confidence=0.1))
        a = m.assess()
        assert len(a.reflections) >= 1
        assert a.reflections[0].kind == ReflectionKind.CONSISTENCY


class TestSnapshots:
    def test_take_snapshot(self):
        m = Mirror()
        m.register_capability(Capability('parse', 'language'))
        snap = m.snapshot()
        assert isinstance(snap, StateSnapshot)
        assert len(snap.capabilities) == 1

    def test_diff_snapshots(self):
        m = Mirror(MirrorConfig(auto_reflect=False))
        m.register_capability(Capability('a', 'd'))
        s1 = m.snapshot()
        m.register_capability(Capability('b', 'd'))
        s2 = m.snapshot()
        diff = m.diff_snapshots(s1, s2)
        assert 'b' in diff['capabilities_added']
        assert diff['time_delta'] >= 0

    def test_snapshot_emits_event(self):
        events = []
        m = Mirror()
        m.on('snapshot:taken', lambda e: events.append(e))
        m.snapshot()
        assert len(events) == 1


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        m = Mirror()
        unsub = m.on('capability:registered', lambda e: events.append(1))
        m.register_capability(Capability('a', 'd'))
        unsub()
        m.register_capability(Capability('b', 'd'))
        assert len(events) == 1
