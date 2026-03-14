"""Tests for registry -- Level 7 Primitive."""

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
_mod = _load_module('test_l7_registry', os.path.join(_here, '__init__.py'))

Registry = _mod.Registry
RegistryConfig = _mod.RegistryConfig
RegistryStatus = _mod.RegistryStatus
PrimitiveMetadata = _mod.PrimitiveMetadata
RegistryEntry = _mod.RegistryEntry
BreakingChange = _mod.BreakingChange
registry_fn = _mod.registry


# -- Helpers -----------------------------------------------------------------

def _prim(name, **kw):
    defaults = dict(level=0, lang='typescript', version=1,
                    composes_from=[], tags=[], description=f'The {name} primitive')
    defaults.update(kw)
    return PrimitiveMetadata(name=name, **defaults)


# -- Tests -------------------------------------------------------------------

class TestRegistryBasic:
    def test_factory_function(self):
        r = registry_fn()
        assert isinstance(r, Registry)

    def test_initial_status(self):
        r = Registry()
        s = r.status()
        assert s.total_primitives == 0


class TestPublish:
    def test_publish_adds(self):
        r = Registry()
        entry = r.publish(_prim('identity'))
        assert entry.primitive.name == 'identity'
        assert not entry.deprecated

    def test_publish_event(self):
        events = []
        r = Registry()
        r.on('primitive:published', lambda e: events.append(e))
        r.publish(_prim('identity'))
        assert len(events) == 1

    def test_publish_tracks_dependents(self):
        r = Registry()
        r.publish(_prim('identity'))
        r.publish(_prim('pipe', composes_from=['identity']))
        assert 'pipe' in r.dependents('identity')

    def test_status_count(self):
        r = Registry()
        r.publish(_prim('identity'))
        r.publish(_prim('compose'))
        assert r.status().total_primitives == 2


class TestFind:
    def test_find_matches(self):
        r = Registry()
        r.publish(_prim('validator', tags=['validation', 'financial'],
                         description='Validates financial data'))
        r.publish(_prim('identity', description='Returns input unchanged'))
        results = r.find('financial validation')
        assert len(results) >= 1
        assert results[0].primitive.name == 'validator'

    def test_find_no_match(self):
        r = Registry()
        r.publish(_prim('identity'))
        assert r.find('quantum entanglement') == []

    def test_find_hit_event(self):
        events = []
        r = Registry()
        r.publish(_prim('identity'))
        r.on('search:hit', lambda e: events.append(e))
        r.find('identity')
        assert len(events) == 1

    def test_find_miss_event(self):
        events = []
        r = Registry()
        r.on('search:miss', lambda e: events.append(e))
        r.find('nonexistent')
        assert len(events) == 1

    def test_find_cache(self):
        r = Registry()
        r.publish(_prim('identity'))
        r.find('identity')
        results = r.find('identity')
        assert len(results) == 1

    def test_find_excludes_deprecated(self):
        r = Registry()
        r.publish(_prim('old', tags=['validation']))
        r.deprecate('old')
        assert r.find('validation') == []


class TestResolve:
    def test_resolve_by_name(self):
        r = Registry()
        r.publish(_prim('identity'))
        entry = r.resolve('identity')
        assert entry is not None
        assert entry.primitive.name == 'identity'

    def test_resolve_by_name_and_lang(self):
        r = Registry()
        r.publish(_prim('identity', lang='typescript'))
        r.publish(_prim('identity', lang='python'))
        entry = r.resolve('identity', 'python')
        assert entry is not None
        assert entry.primitive.lang == 'python'

    def test_resolve_unknown(self):
        r = Registry()
        assert r.resolve('nope') is None


class TestBreaking:
    def test_detects_removed_deps(self):
        r = Registry()
        r.publish(_prim('identity', composes_from=['core']))
        r.publish(_prim('pipe', composes_from=['identity']))
        changes = r.check_breaking('identity', [])
        assert len(changes) > 0
        assert changes[0].dependent == 'pipe'

    def test_empty_when_no_dependents(self):
        r = Registry()
        r.publish(_prim('identity'))
        assert r.check_breaking('identity', []) == []

    def test_breaking_event(self):
        events = []
        r = Registry()
        r.publish(_prim('identity', composes_from=['core']))
        r.publish(_prim('pipe', composes_from=['identity']))
        r.on('breaking:detected', lambda e: events.append(e))
        r.check_breaking('identity', [])
        assert len(events) == 1


class TestDeprecate:
    def test_deprecate(self):
        r = Registry()
        r.publish(_prim('old'))
        assert r.deprecate('old') is True

    def test_deprecate_unknown(self):
        r = Registry()
        assert r.deprecate('nope') is False


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        r = Registry()
        unsub = r.on('primitive:published', lambda e: events.append(1))
        r.publish(_prim('a'))
        unsub()
        r.publish(_prim('b'))
        assert len(events) == 1
