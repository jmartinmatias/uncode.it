"""Tests for genesis -- Level 7 Primitive."""

from __future__ import annotations

import asyncio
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
_mod = _load_module('test_l7_genesis', os.path.join(_here, '__init__.py'))

Genesis = _mod.Genesis
GenesisConfig = _mod.GenesisConfig
GenesisStatus = _mod.GenesisStatus
DomainAnalysis = _mod.DomainAnalysis
Subsystem = _mod.Subsystem
SpawnedFactory = _mod.SpawnedFactory
genesis_fn = _mod.genesis


# -- Helpers -----------------------------------------------------------------

def _default_config():
    return GenesisConfig(
        known_primitives=['identity', 'pipe', 'map', 'filter', 'reduce',
                          'store', 'cache', 'router', 'validator'],
    )


# -- Tests -------------------------------------------------------------------

class TestGenesisBasic:
    def test_factory_function(self):
        g = genesis_fn()
        assert isinstance(g, Genesis)

    def test_initial_status(self):
        g = Genesis()
        s = g.status()
        assert s.spawned == 0

    def test_no_spawned(self):
        g = Genesis()
        assert g.spawned() == []


class TestAnalyze:
    def test_decomposes_spec(self):
        g = Genesis(_default_config())
        analysis = g.analyze('Build a data store with caching. Add a router for APIs.')
        assert len(analysis.subsystems) >= 2
        assert len(analysis.domain) > 0

    def test_maps_known_primitives(self):
        g = Genesis(_default_config())
        analysis = g.analyze('Use identity and pipe for data flow. Add cache.')
        all_mapped = []
        for s in analysis.subsystems:
            all_mapped.extend(s.mapped_primitives)
        assert 'identity' in all_mapped or 'pipe' in all_mapped

    def test_identifies_gaps(self):
        g = Genesis(_default_config())
        analysis = g.analyze('Build a quantum teleporter with warp drive')
        assert len(analysis.gaps) > 0

    def test_calculates_coverage(self):
        g = Genesis(_default_config())
        analysis = g.analyze('Use identity and pipe. Build a quantum system.')
        assert 0.0 <= analysis.coverage <= 1.0

    def test_emits_analyzed_event(self):
        events = []
        g = Genesis(_default_config())
        g.on('domain:analyzed', lambda e: events.append(e))
        g.analyze('Build something')
        assert len(events) == 1

    def test_emits_mapped_event(self):
        mapped = []
        g = Genesis(_default_config())
        g.on('primitive:mapped', lambda e: mapped.append(e['primitive']))
        g.analyze('Build with identity and cache')
        assert len(mapped) > 0

    def test_emits_gap_event(self):
        gaps = []
        g = Genesis(_default_config())
        g.on('primitive:gap', lambda e: gaps.append(e))
        g.analyze('Build a quantum teleporter')
        assert len(gaps) > 0


class TestSpawn:
    @pytest.mark.asyncio
    async def test_spawn_creates_factory(self):
        g = Genesis(_default_config())
        spawned = await g.spawn('Build a data processor')
        assert spawned.factory is not None
        assert len(spawned.domain) > 0

    @pytest.mark.asyncio
    async def test_spawn_adds_to_list(self):
        g = Genesis(_default_config())
        await g.spawn('Build a validator system')
        assert len(g.spawned()) == 1

    @pytest.mark.asyncio
    async def test_spawn_events(self):
        events = []
        g = Genesis(_default_config())
        g.on('factory:spawning', lambda e: events.append('spawning'))
        g.on('factory:spawned', lambda e: events.append('spawned'))
        await g.spawn('Build a thing')
        assert 'spawning' in events
        assert 'spawned' in events

    @pytest.mark.asyncio
    async def test_spawn_includes_analysis(self):
        g = Genesis(_default_config())
        spawned = await g.spawn('Use cache and store for state')
        assert len(spawned.analysis.subsystems) > 0

    @pytest.mark.asyncio
    async def test_status_tracks_spawned(self):
        g = Genesis(_default_config())
        await g.spawn('Domain A')
        await g.spawn('Domain B')
        assert g.status().spawned == 2


class TestUnsubscribe:
    def test_unsubscribe(self):
        events = []
        g = Genesis(_default_config())
        unsub = g.on('domain:analyzed', lambda e: events.append(1))
        g.analyze('A')
        unsub()
        g.analyze('B')
        assert len(events) == 1
