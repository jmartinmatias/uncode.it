"""Tests for empathy -- Level 10 Primitive."""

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
_mod = _load_module('test_l10_empathy', os.path.join(_here, '__init__.py'))

Empathy = _mod.Empathy
EmpathyConfig = _mod.EmpathyConfig
EmpathyStatus = _mod.EmpathyStatus
UserSignal = _mod.UserSignal
Intent = _mod.Intent
IntentKind = _mod.IntentKind
Preference = _mod.Preference
Adaptation = _mod.Adaptation
AdaptationKind = _mod.AdaptationKind
ExpertiseLevel = _mod.ExpertiseLevel
Sentiment = _mod.Sentiment
UserModel = _mod.UserModel
empathy_fn = _mod.empathy


# -- Tests -------------------------------------------------------------------

class TestEmpathyBasic:
    def test_factory_function(self):
        emp = empathy_fn('user-1')
        assert isinstance(emp, Empathy)

    def test_initial_status(self):
        emp = Empathy('user-1')
        s = emp.status()
        assert isinstance(s, EmpathyStatus)
        assert s.user_id == 'user-1'
        assert s.signals_received == 0

    def test_empty_user_id_raises(self):
        with pytest.raises(ValueError):
            Empathy('')


class TestSignals:
    def test_observe_signal(self):
        emp = Empathy('u1')
        sig = emp.observe(UserSignal('action', 'click'))
        assert sig.kind == 'action'
        assert emp.status().signals_received == 1

    def test_empty_kind_raises(self):
        emp = Empathy('u1')
        with pytest.raises(ValueError):
            emp.observe(UserSignal('', 'val'))

    def test_observe_emits_event(self):
        events = []
        emp = Empathy('u1')
        emp.on('signal:observed', lambda e: events.append(e))
        emp.observe(UserSignal('action', 'click'))
        assert len(events) == 1

    def test_signal_window_trimming(self):
        emp = Empathy('u1', EmpathyConfig(signal_window=5))
        for i in range(10):
            emp.observe(UserSignal('action', f'a{i}'))
        assert len(emp.signals()) == 5

    def test_filter_signals_by_kind(self):
        emp = Empathy('u1')
        emp.observe(UserSignal('action', 'click'))
        emp.observe(UserSignal('nav', 'back'))
        assert len(emp.signals(kind='action')) == 1

    def test_auto_detect_frustration(self):
        emp = Empathy('u1')
        emp.observe(UserSignal('action', 'rapid-undo'))
        model = emp.model()
        assert model.sentiment == Sentiment.FRUSTRATED

    def test_auto_detect_satisfaction(self):
        emp = Empathy('u1')
        emp.observe(UserSignal('action', 'complete'))
        model = emp.model()
        assert model.sentiment == Sentiment.SATISFIED


class TestExpertise:
    def test_update_expertise(self):
        emp = Empathy('u1')
        emp.update_expertise(ExpertiseLevel.EXPERT)
        assert emp.model().expertise == ExpertiseLevel.EXPERT

    def test_estimate_expertise_low(self):
        emp = Empathy('u1')
        level = emp.estimate_expertise(0.1)
        assert level in (ExpertiseLevel.NOVICE, ExpertiseLevel.BEGINNER)

    def test_estimate_expertise_high(self):
        emp = Empathy('u1')
        level = emp.estimate_expertise(0.95)
        assert level in (ExpertiseLevel.ADVANCED, ExpertiseLevel.EXPERT)

    def test_expertise_emits_event(self):
        events = []
        emp = Empathy('u1')
        emp.on('expertise:updated', lambda e: events.append(e))
        emp.update_expertise(ExpertiseLevel.NOVICE)
        assert len(events) == 1


class TestSentiment:
    def test_update_sentiment(self):
        emp = Empathy('u1')
        emp.update_sentiment(Sentiment.DELIGHTED)
        assert emp.model().sentiment == Sentiment.DELIGHTED

    def test_estimate_sentiment(self):
        emp = Empathy('u1')
        s = emp.estimate_sentiment(0.0)
        assert s == Sentiment.FRUSTRATED


class TestIntents:
    def test_infer_intent(self):
        emp = Empathy('u1')
        intent = emp.infer_intent(IntentKind.DEBUG, 'User is debugging')
        assert intent.kind == IntentKind.DEBUG
        assert emp.status().intents_inferred == 1

    def test_empty_description_raises(self):
        emp = Empathy('u1')
        with pytest.raises(ValueError):
            emp.infer_intent(IntentKind.DEBUG, '')

    def test_primary_intent(self):
        emp = Empathy('u1')
        emp.infer_intent(IntentKind.EXPLORE, 'Browsing', confidence=0.3)
        emp.infer_intent(IntentKind.DEBUG, 'Debugging', confidence=0.9)
        assert emp.primary_intent().kind == IntentKind.DEBUG

    def test_primary_intent_none(self):
        emp = Empathy('u1')
        emp.infer_intent(IntentKind.EXPLORE, 'Low conf', confidence=0.1)
        assert emp.primary_intent() is None

    def test_filter_intents_by_kind(self):
        emp = Empathy('u1')
        emp.infer_intent(IntentKind.DEBUG, 'd1')
        emp.infer_intent(IntentKind.LEARN, 'l1')
        assert len(emp.intents(kind=IntentKind.DEBUG)) == 1


class TestPreferences:
    def test_learn_preference(self):
        emp = Empathy('u1')
        pref = emp.learn_preference(Preference('theme', 'dark'))
        assert pref.key == 'theme'
        assert emp.status().preferences_learned == 1

    def test_empty_key_raises(self):
        emp = Empathy('u1')
        with pytest.raises(ValueError):
            emp.learn_preference(Preference('', 'val'))

    def test_get_preference(self):
        emp = Empathy('u1')
        emp.learn_preference(Preference('theme', 'dark'))
        assert emp.get_preference('theme').value == 'dark'
        assert emp.get_preference('missing') is None

    def test_remove_preference(self):
        emp = Empathy('u1')
        emp.learn_preference(Preference('theme', 'dark'))
        removed = emp.remove_preference('theme')
        assert removed.key == 'theme'
        assert emp.status().preferences_learned == 0

    def test_remove_unknown_raises(self):
        emp = Empathy('u1')
        with pytest.raises(KeyError):
            emp.remove_preference('nope')


class TestAdaptations:
    def test_adapt(self):
        emp = Empathy('u1')
        a = emp.adapt(AdaptationKind.VERBOSITY, 'high', 'User is novice')
        assert a.kind == AdaptationKind.VERBOSITY
        assert emp.status().adaptations_active == 1

    def test_empty_reason_raises(self):
        emp = Empathy('u1')
        with pytest.raises(ValueError):
            emp.adapt(AdaptationKind.VERBOSITY, 'high', '')

    def test_remove_adaptation(self):
        emp = Empathy('u1')
        emp.adapt(AdaptationKind.VERBOSITY, 'high', 'reason')
        removed = emp.remove_adaptation(AdaptationKind.VERBOSITY)
        assert removed.kind == AdaptationKind.VERBOSITY

    def test_remove_unknown_raises(self):
        emp = Empathy('u1')
        with pytest.raises(KeyError):
            emp.remove_adaptation(AdaptationKind.TONE)

    def test_suggest_adaptations_for_novice(self):
        emp = Empathy('u1')
        emp.update_expertise(ExpertiseLevel.NOVICE)
        suggestions = emp.suggest_adaptations()
        kinds = {s.kind for s in suggestions}
        assert AdaptationKind.VERBOSITY in kinds

    def test_suggest_adaptations_for_frustrated(self):
        emp = Empathy('u1')
        emp.update_sentiment(Sentiment.FRUSTRATED)
        suggestions = emp.suggest_adaptations()
        kinds = {s.kind for s in suggestions}
        assert AdaptationKind.PACING in kinds


class TestModel:
    def test_build_model(self):
        emp = Empathy('u1')
        emp.observe(UserSignal('action', 'click'))
        emp.infer_intent(IntentKind.EXPLORE, 'Browsing')
        model = emp.model()
        assert isinstance(model, UserModel)
        assert model.user_id == 'u1'
        assert model.interaction_count == 1
        assert len(model.intents) == 1


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        emp = Empathy('u1')
        unsub = emp.on('signal:observed', lambda e: events.append(1))
        emp.observe(UserSignal('a', 'v'))
        unsub()
        emp.observe(UserSignal('a', 'v2'))
        assert len(events) == 1
