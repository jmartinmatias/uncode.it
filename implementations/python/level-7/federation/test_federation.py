"""Tests for federation -- Level 7 Primitive."""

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
_mod = _load_module('test_l7_federation', os.path.join(_here, '__init__.py'))

Federation = _mod.Federation
FederationConfig = _mod.FederationConfig
FederationStatus = _mod.FederationStatus
FactoryCapabilities = _mod.FactoryCapabilities
RouteRequest = _mod.RouteRequest
BroadcastUpdate = _mod.BroadcastUpdate
federation_fn = _mod.federation

# Load L6 factory for test fixtures
_l6 = os.path.normpath(os.path.join(_here, '..', '..', 'level-6'))
_fac_mod = _load_module('test_l7_fed_factory', os.path.join(_l6, 'factory', '__init__.py'))
L6Factory = _fac_mod.Factory
L6FactoryConfig = _fac_mod.FactoryConfig
L6BuildTarget = _fac_mod.BuildTarget


# -- Helpers -----------------------------------------------------------------

def _make_factory(lang='typescript'):
    return L6Factory(L6FactoryConfig(
        name=f'test-{lang}',
        targets=[
            L6BuildTarget(name='identity', spec='impl identity',
                          builder_fn=lambda s: f'built:{s}'),
            L6BuildTarget(name='pipe', spec='impl pipe',
                          builder_fn=lambda s: f'built:{s}'),
        ],
    ))


def _caps(lang='typescript', levels=None, domain=None):
    return FactoryCapabilities(
        languages=[lang], levels=levels or [0, 1], domain=domain,
    )


# -- Tests -------------------------------------------------------------------

class TestFederationBasic:
    def test_factory_function(self):
        f = federation_fn()
        assert isinstance(f, Federation)

    def test_initial_status(self):
        f = Federation()
        s = f.status()
        assert isinstance(s, FederationStatus)
        assert s.factories == 0
        assert s.total_builds == 0

    @pytest.mark.asyncio
    async def test_context_manager(self):
        async with Federation() as f:
            assert f.status().factories == 0


class TestFactoryManagement:
    def test_add_factory(self):
        f = Federation()
        f.add_factory('ts', _make_factory(), _caps())
        assert f.status().factories == 1
        assert 'ts' in f.factory_names()

    def test_add_emits_event(self):
        events = []
        f = Federation()
        f.on('factory:added', lambda e: events.append(e))
        f.add_factory('ts', _make_factory(), _caps())
        assert len(events) == 1

    def test_remove_factory(self):
        f = Federation()
        f.add_factory('ts', _make_factory(), _caps())
        assert f.remove_factory('ts') is True
        assert f.status().factories == 0

    def test_remove_unknown(self):
        f = Federation()
        assert f.remove_factory('nope') is False


class TestRouting:
    @pytest.mark.asyncio
    async def test_route_to_matching(self):
        async with Federation() as f:
            f.add_factory('ts', _make_factory(), _caps())
            result = await f.route(RouteRequest(
                lang='typescript', level=0, primitive='identity',
            ))
            assert result.ok is True

    @pytest.mark.asyncio
    async def test_route_no_match(self):
        async with Federation() as f:
            f.add_factory('ts', _make_factory(), _caps())
            result = await f.route(RouteRequest(
                lang='rust', level=0, primitive='identity',
            ))
            assert result.ok is False
            assert result.error is not None

    @pytest.mark.asyncio
    async def test_route_emits_event(self):
        events = []
        async with Federation() as f:
            f.add_factory('ts', _make_factory(), _caps())
            f.on('request:routed', lambda e: events.append(e))
            await f.route(RouteRequest(
                lang='typescript', level=0, primitive='identity',
            ))
        assert len(events) == 1

    @pytest.mark.asyncio
    async def test_route_prefers_domain(self):
        routed_to = []
        async with Federation(FederationConfig(routing_strategy='domain')) as f:
            f.add_factory('general', _make_factory(), _caps())
            f.add_factory('finance', _make_factory(), _caps(domain='finance'))
            f.on('request:routed', lambda e: routed_to.append(e['factory']))
            await f.route(RouteRequest(
                lang='typescript', level=0, primitive='identity',
                domain='finance',
            ))
        assert routed_to == ['finance']


class TestBroadcast:
    @pytest.mark.asyncio
    async def test_broadcast_reaches_all(self):
        async with Federation() as f:
            f.add_factory('a', _make_factory(), _caps())
            f.add_factory('b', _make_factory(), _caps())
            results = await f.broadcast(BroadcastUpdate(type='health-check'))
            assert len(results) == 2
            assert all(r.applied for r in results)

    @pytest.mark.asyncio
    async def test_broadcast_emits_event(self):
        events = []
        async with Federation() as f:
            f.add_factory('a', _make_factory(), _caps())
            f.on('broadcast:sent', lambda e: events.append(e))
            await f.broadcast(BroadcastUpdate(type='health-check'))
        assert len(events) == 1


class TestStatus:
    @pytest.mark.asyncio
    async def test_status_tracks_builds(self):
        async with Federation() as f:
            f.add_factory('ts', _make_factory(), _caps())
            await f.route(RouteRequest(
                lang='typescript', level=0, primitive='identity',
            ))
            s = f.status()
            assert s.total_builds == 1
            assert s.healthy == 1


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        f = Federation()
        unsub = f.on('factory:added', lambda e: events.append(1))
        f.add_factory('a', _make_factory(), _caps())
        unsub()
        f.add_factory('b', _make_factory(), _caps())
        assert len(events) == 1


# ─── Found while writing the federation's rules (29 Nov 2026) ───

def test_a_second_factory_of_the_same_name_is_refused():
    fed = Federation()
    fed.add_factory('a', _make_factory(), _caps())
    with pytest.raises(ValueError):
        fed.add_factory('a', _make_factory(), _caps(lang='python'))
    assert fed.factories() == ['a']


def test_a_factory_without_a_language_is_refused():
    fed = Federation()
    with pytest.raises(ValueError):
        fed.add_factory('a', _make_factory(), FactoryCapabilities(languages=[], levels=[0]))


def test_the_pool_has_a_limit():
    fed = Federation(FederationConfig(max_factories=1))
    fed.add_factory('a', _make_factory(), _caps())
    with pytest.raises(ValueError):
        fed.add_factory('b', _make_factory(), _caps())


@pytest.mark.asyncio
async def test_under_load_a_busy_factory_is_still_chosen_when_it_is_the_only_one():
    fed = Federation(FederationConfig(routing_strategy='load'))
    fed.add_factory('only', _make_factory(), _caps())
    for _ in range(12):
        r = await fed.route(RouteRequest(lang='typescript', level=5, primitive='identity'))
        assert r.factory_name == 'only'


def test_destroy_empties_the_pool():
    fed = Federation()
    fed.add_factory('a', _make_factory(), _caps())
    fed.destroy()
    assert fed.factories() == [] and fed.status().factories == 0


@pytest.mark.asyncio
async def test_an_offline_factory_is_never_chosen():
    # Nothing in the spec's operations makes a factory offline; the state is set by hand here.
    fed = Federation()
    fed.add_factory('a', _make_factory(), _caps(levels=[0]))
    fed.add_factory('b', _make_factory(), _caps(levels=[1]))
    fed._pool['a'].health = _mod.FactoryHealth.OFFLINE
    r = await fed.route(RouteRequest(lang='typescript', level=0, primitive='identity'))
    assert r.factory_name == 'b'
    fed._pool['b'].health = _mod.FactoryHealth.OFFLINE
    r = await fed.route(RouteRequest(lang='typescript', level=0, primitive='identity'))
    assert not r.ok and r.factory_name == 'none'


def test_a_name_of_spaces_is_refused():
    with pytest.raises(ValueError):
        Federation().add_factory('   ', _make_factory(), _caps())
