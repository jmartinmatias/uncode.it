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


# ─── Found while writing the registry's rules (29 Nov 2026) ───

def test_a_deprecated_entry_leaves_a_cached_search():
    r = Registry()
    r.publish(_prim('alpha', tags=['fast']))
    assert [e.primitive.name for e in r.find('fast')] == ['alpha']
    r.deprecate('alpha')
    assert r.find('fast') == []


def test_a_name_with_a_colon_is_refused():
    r = Registry()
    with pytest.raises(ValueError):
        r.publish(_prim('a:b'))
    assert r.status().total_primitives == 0


def test_resolve_in_a_language_skips_deprecated():
    r = Registry()
    r.publish(_prim('alpha', lang='go'))
    r.deprecate('alpha')
    assert r.resolve('alpha', 'go') is None


def test_dependents_do_not_depend_on_the_publish_order():
    r = Registry()
    r.publish(_prim('pipe', composes_from=['identity']))
    r.publish(_prim('identity'))
    assert r.dependents('identity') == ['pipe']
    r.publish(_prim('identity', version=2))  # republishing keeps them
    assert r.resolve('identity').dependents == ['pipe']


def test_the_registry_hands_out_copies():
    r = Registry()
    e = r.publish(_prim('alpha', tags=['fast']))
    e.primitive.tags.append('slow')
    r.find('fast')[0].primitive.composes_from.append('x')
    assert r.resolve('alpha').primitive.tags == ['fast']
    assert r.resolve('alpha').primitive.composes_from == []


def test_search_matches_whole_words():
    r = Registry()
    r.publish(_prim('identity', description='returns its input'))
    assert r.find('id') == []


def test_the_search_cache_is_emptied_past_1000_searches():
    r = Registry()
    for k in range(1500):
        r.find('q%d' % k)
    assert len(r._search_cache) <= 1000


def test_a_name_of_spaces_is_refused():
    with pytest.raises(ValueError):
        Registry().publish(_prim('   '))


def test_words_are_cut_at_every_character_that_is_not_a_letter_or_a_digit():
    # 6 Dec 2026: the cut was at white space and - _ , . : ; only, so "email" was not a word of
    # "(email, url)" nor "key" of "Key/value"; Go cut at the space alone, so a description with a
    # newline or a tab was read differently there
    r = Registry()
    r.publish(_prim('validator', description='Validates input (email, url) against a schema.'))
    r.publish(_prim('cache', description='Key/value store with TTL; evicts least-recently-used entries.'))
    r.publish(_prim('api-client', description='HTTP\nclient with\tretries "quoted" caf\u00e9+na\u00efve 3x/day [v2]'))
    names = lambda q: [e.primitive.name for e in r.find(q)]
    for q in ('email', 'url', 'EMAIL', '(email)'):
        assert names(q) == ['validator'], q
    for q in ('key', 'value', 'ttl', 'Recently'):
        assert names(q) == ['cache'], q
    for q in ('http', 'client', 'retries', 'quoted', 'caf\u00e9', 'na\u00efve', '3x', 'day', 'v2', 'api'):
        assert names(q) == ['api-client'], q
    assert names('with') == ['cache', 'api-client']
    assert names('caf') == [] and names('/') == [] and names('()') == []


def test_levels_0_to_10_are_taken_and_11_is_refused():
    # 7 Dec 2026 (row 662): the limit was 7, from the time level 7 was the top, so the registry
    # refused the bricks of levels 8 to 10 of its own library.
    reg = Registry()
    for level in (0, 7, 8, 9, 10):
        reg.publish(_prim('brick%d' % level, level=level))
    assert len(reg.list()) == 5
    for level in (11, 12, 99, -1):
        with pytest.raises(ValueError):
            reg.publish(_prim('x', level=level))


# ─── The search, 7 Dec 2026: the start of a word, rare words, the name ───

def _names(r, q):
    return [e.primitive.name for e in r.find(q)]


def test_a_query_word_matches_a_word_with_the_same_first_five_characters():
    # row 529: "approve" found nothing in a registry whose gate is described with "approval"
    r = Registry()
    r.publish(_prim('gate', description='Asks for approval before an action runs'))
    r.publish(_prim('validator', description='Checks input against a schema'))
    r.publish(_prim('identity', description='Returns its input'))
    assert _names(r, 'approve') == ['gate']
    assert _names(r, 'approval') == ['gate']
    assert _names(r, 'valid') == ['validator']
    assert _names(r, 'validation') == ['validator']
    assert _names(r, 'vali') == []            # four characters: whole words only
    assert _names(r, 'id') == []              # "id" is not "identity"
    assert _names(r, 'ident') == ['identity']
    assert _names(r, 'schematic') == ['validator']   # "schema" and "schematic" share six
    assert _names(r, 'scheme') == ['validator']      # five: "schem"
    assert _names(r, 'school') == []                 # three
    assert _names(r, 'appro') == ['gate']
    assert _names(r, 'apply') == []           # shares "app" only


def test_the_five_characters_are_counted_as_characters():
    # "𝒜" is one letter (two units in UTF-16, four bytes in UTF-8): "𝒜bcd" has four characters
    r = Registry()
    r.publish(_prim('one', description='\U0001d49cbcdxyz'))
    r.publish(_prim('two', description='naïveté'))
    assert _names(r, '\U0001d49cbcd') == []
    assert _names(r, '\U0001d49cbcdx') == ['one']
    assert _names(r, 'naïve') == ['two']
    assert _names(r, 'NAÏVE') == ['two']


def test_a_rare_word_weighs_more_than_a_common_one():
    # README of examples/catalog-on-registry, point 3: "that" and "a" brought unrelated bricks in
    r = Registry()
    r.publish(_prim('compose', description='a function that applies one function after another'))
    r.publish(_prim('constant', description='a function that always gives one value'))
    r.publish(_prim('partial', description='a function that has some arguments fixed'))
    r.publish(_prim('journal', description='survives crash: every write is on disk first'))
    # 4 live entries: "that" and "a" are in 3 (weight 1 each), "survives" and "crash" in 1 (weight 4 each)
    assert _names(r, 'log that survives a crash') == ['journal', 'compose', 'constant', 'partial']
    # a word that matches nothing ("log") changes nothing
    assert _names(r, 'that survives a crash') == ['journal', 'compose', 'constant', 'partial']
    # a word asked twice counts once: 2 for "that a" in three entries, 4 for "crash" in one
    assert _names(r, 'that that that a a a crash')[0] == 'journal'


def test_a_search_for_a_name_lists_that_brick_first():
    # point 4: "retry" listed fallback before retry, both holding the word once
    r = Registry()
    r.publish(_prim('fallback', description='what to do when a retry gives up'))
    r.publish(_prim('retry', description='tries again after a failure'))
    r.publish(_prim('door', description='the gateway of a house, with a retry'))
    r.publish(_prim('api-gateway', description='one door for every request'))
    assert _names(r, 'retry') == ['retry', 'fallback', 'door']
    assert _names(r, 'gateway') == ['api-gateway', 'door']      # one word of a name of two
    assert _names(r, 'api gateway')[0] == 'api-gateway'


def test_a_publish_or_a_deprecate_makes_every_cached_search_stale():
    # the weights are worked out from all live entries, so any change of the catalog changes them
    r = Registry()
    r.publish(_prim('a1', description='red'))
    r.publish(_prim('b1', description='blue'))
    assert _names(r, 'red blue') == ['a1', 'b1']        # 2 and 2: the order of publishing
    r.publish(_prim('c1', description='red'))
    r.publish(_prim('d1', description='red'))
    assert _names(r, 'red blue') == ['b1', 'a1', 'c1', 'd1']   # 4 live: blue weighs 4, red 1
    r.deprecate('c1')
    r.deprecate('d1')
    assert _names(r, 'red blue') == ['a1', 'b1']
