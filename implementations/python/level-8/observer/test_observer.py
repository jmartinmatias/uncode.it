"""Tests for observer -- Level 8 Primitive."""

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
_mod = _load_module('test_l8_observer', os.path.join(_here, '__init__.py'))

Observer = _mod.Observer
ObserverConfig = _mod.ObserverConfig
ObserverStatus = _mod.ObserverStatus
PrimitiveSnapshot = _mod.PrimitiveSnapshot
CompositionPattern = _mod.CompositionPattern
Insight = _mod.Insight
InsightKind = _mod.InsightKind
Anomaly = _mod.Anomaly
AnomalyKind = _mod.AnomalyKind
EcosystemSnapshot = _mod.EcosystemSnapshot
observer_fn = _mod.observer


# -- Helpers -----------------------------------------------------------------

def _snap(name, level=0, lang='python', score=4.0, composes_from=(),
          tags=(), dependents_count=0, deprecated=False):
    return PrimitiveSnapshot(
        name=name, level=level, lang=lang, score=score,
        composes_from=tuple(composes_from), tags=tuple(tags),
        dependents_count=dependents_count, deprecated=deprecated,
    )


def _sample_ecosystem():
    return [
        _snap('identity', level=0, score=5.0),
        _snap('pipe', level=1, score=4.5, composes_from=('identity', 'compose')),
        _snap('map', level=1, score=4.0, composes_from=('identity', 'compose')),
        _snap('filter', level=1, score=3.8, composes_from=('identity', 'predicate')),
        _snap('reduce', level=2, score=4.2, composes_from=('identity', 'compose')),
        _snap('store', level=3, score=4.0, composes_from=('identity',)),
        _snap('cache', level=3, score=3.5, composes_from=('store',), dependents_count=2),
        _snap('router', level=4, score=4.8, composes_from=('pipe', 'matcher')),
    ]


# -- Tests -------------------------------------------------------------------

class TestObserverBasic:
    def test_factory_function(self):
        obs = observer_fn()
        assert isinstance(obs, Observer)

    def test_initial_status(self):
        obs = Observer()
        s = obs.status()
        assert isinstance(s, ObserverStatus)
        assert s.ecosystems_monitored == 0
        assert s.patterns_detected == 0

    def test_no_ecosystems(self):
        obs = Observer()
        assert obs.ecosystem_names() == []


class TestEcosystemManagement:
    def test_add_ecosystem(self):
        obs = Observer()
        eco = obs.add_ecosystem('main', _sample_ecosystem())
        assert eco.name == 'main'
        assert len(eco.primitives) == 8
        assert obs.status().ecosystems_monitored == 1

    def test_add_emits_event(self):
        events = []
        obs = Observer()
        obs.on('ecosystem:added', lambda e: events.append(e))
        obs.add_ecosystem('main', _sample_ecosystem())
        assert len(events) == 1
        assert events[0]['name'] == 'main'

    def test_add_empty_name_raises(self):
        obs = Observer()
        with pytest.raises(ValueError):
            obs.add_ecosystem('', [])

    def test_remove_ecosystem(self):
        obs = Observer()
        obs.add_ecosystem('main', _sample_ecosystem())
        assert obs.remove_ecosystem('main') is True
        assert obs.status().ecosystems_monitored == 0

    def test_remove_unknown(self):
        obs = Observer()
        assert obs.remove_ecosystem('nope') is False


class TestPatternDetection:
    def test_detects_composition_patterns(self):
        obs = Observer()
        obs.add_ecosystem('main', _sample_ecosystem())
        patterns = obs.detect_patterns()
        assert len(patterns) > 0

    def test_pattern_has_frequency(self):
        obs = Observer()
        obs.add_ecosystem('main', _sample_ecosystem())
        patterns = obs.detect_patterns()
        # identity+compose appears in pipe, map, reduce => freq >= 3
        ic = [p for p in patterns
              if frozenset({'identity', 'compose'}) == p.primitives]
        assert len(ic) == 1
        assert ic[0].frequency >= 3

    def test_pattern_emits_event(self):
        events = []
        obs = Observer()
        obs.on('pattern:detected', lambda e: events.append(e))
        obs.add_ecosystem('main', _sample_ecosystem())
        obs.detect_patterns()
        assert len(events) > 0

    def test_min_frequency_config(self):
        obs = Observer(ObserverConfig(min_pattern_frequency=100))
        obs.add_ecosystem('main', _sample_ecosystem())
        patterns = obs.detect_patterns()
        assert len(patterns) == 0


class TestInsightGeneration:
    def test_generates_merge_candidates(self):
        # pipe and map have identical compositions => merge candidate
        obs = Observer()
        obs.add_ecosystem('main', _sample_ecosystem())
        insights = obs.generate_insights()
        merges = [i for i in insights if i.kind == InsightKind.MERGE_CANDIDATE]
        assert len(merges) > 0

    def test_generates_deprecation_candidates(self):
        obs = Observer()
        prims = [
            _snap('old-thing', score=1.0, dependents_count=0),
            _snap('good-thing', score=5.0, dependents_count=3),
        ]
        obs.add_ecosystem('test', prims)
        insights = obs.generate_insights()
        deprecations = [i for i in insights
                        if i.kind == InsightKind.DEPRECATION_CANDIDATE]
        assert len(deprecations) == 1
        assert 'old-thing' in deprecations[0].primitives

    def test_generates_quality_trends(self):
        obs = Observer()
        # First snapshot: low scores
        obs.add_ecosystem('eco', [_snap('a', score=2.0), _snap('b', score=2.0)])
        # Second snapshot: high scores
        obs.add_ecosystem('eco', [_snap('a', score=4.5), _snap('b', score=4.5)])
        insights = obs.generate_insights()
        trends = [i for i in insights if i.kind == InsightKind.QUALITY_TREND]
        assert len(trends) == 1
        assert 'improving' in trends[0].title

    def test_insight_emits_event(self):
        events = []
        obs = Observer()
        obs.on('insight:new', lambda e: events.append(e))
        obs.add_ecosystem('main', [
            _snap('low', score=1.0, dependents_count=0),
        ])
        obs.generate_insights()
        assert len(events) > 0


class TestAnomalyDetection:
    def test_detects_orphan_dependency(self):
        obs = Observer()
        prims = [_snap('pipe', composes_from=('nonexistent',))]
        obs.add_ecosystem('test', prims)
        anomalies = obs.detect_anomalies()
        orphans = [a for a in anomalies if a.kind == AnomalyKind.ORPHAN_PRIMITIVE]
        assert len(orphans) == 1

    def test_detects_over_composition(self):
        obs = Observer(ObserverConfig(max_composition_depth=2))
        prims = [_snap('bloated', composes_from=('a', 'b', 'c', 'd'))]
        obs.add_ecosystem('test', prims)
        anomalies = obs.detect_anomalies()
        over = [a for a in anomalies if a.kind == AnomalyKind.OVER_COMPOSITION]
        assert len(over) == 1

    def test_detects_score_drop(self):
        obs = Observer(ObserverConfig(anomaly_score_drop_threshold=1.0))
        obs.add_ecosystem('eco', [_snap('a', score=5.0)])
        obs.add_ecosystem('eco', [_snap('a', score=3.0)])
        anomalies = obs.detect_anomalies()
        drops = [a for a in anomalies if a.kind == AnomalyKind.SCORE_DROP]
        assert len(drops) == 1

    def test_anomaly_emits_event(self):
        events = []
        obs = Observer()
        obs.on('anomaly:detected', lambda e: events.append(e))
        obs.add_ecosystem('test', [_snap('x', composes_from=('ghost',))])
        obs.detect_anomalies()
        assert len(events) > 0


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        obs = Observer()
        unsub = obs.on('ecosystem:added', lambda e: events.append(1))
        obs.add_ecosystem('a', [])
        unsub()
        obs.add_ecosystem('b', [])
        assert len(events) == 1
