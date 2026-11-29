"""
Test suite for store primitive — Level 3.

Covers: get/set, update with fn, lens-focused update, subscribe/unsubscribe,
select with deduplication, transaction batching, undo/redo, history, computed caching.
"""

import pytest
import sys
import os
import importlib.util

# Load this module's __init__.py by file path to avoid naming conflicts
_HERE = os.path.dirname(os.path.abspath(__file__))
_INIT_PATH = os.path.join(_HERE, '__init__.py')
_SPEC = importlib.util.spec_from_file_location('store_l3', _INIT_PATH)
_store_mod = importlib.util.module_from_spec(_SPEC)
sys.modules['store_l3'] = _store_mod
_SPEC.loader.exec_module(_store_mod)

store = _store_mod.store
Store = _store_mod.Store

_here = os.path.dirname(os.path.abspath(__file__))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

_lens_spec = importlib.util.spec_from_file_location('test_store_lens', os.path.join(_l2, 'lens', '__init__.py'))
_lens_mod = importlib.util.module_from_spec(_lens_spec)
_lens_spec.loader.exec_module(_lens_mod)  # type: ignore

lens = _lens_mod.lens
key_lens = _lens_mod.key_lens


class TestStoreGetSet:
    """Test basic get and set operations."""

    def test_get_returns_initial_state(self):
        s = store({'count': 0})
        assert s.get() == {'count': 0}

    def test_set_replaces_state(self):
        s = store({'count': 0})
        s.set({'count': 42})
        assert s.get() == {'count': 42}

    def test_set_is_immutable_original_untouched(self):
        initial = {'count': 0}
        s = store(initial)
        s.set({'count': 1})
        assert initial['count'] == 0

    def test_get_with_lens_returns_focused_value(self):
        count_lens = key_lens('count')
        s = store({'count': 7, 'name': 'Alice'})
        assert s.get(count_lens) == 7

    def test_set_updates_state_to_new_value(self):
        s = store({'x': 1})
        s.set({'x': 99})
        assert s.get()['x'] == 99


class TestStoreUpdate:
    """Test the update method."""

    def test_update_with_fn_transforms_state(self):
        s = store({'count': 5})
        s.update(lambda st: {**st, 'count': st['count'] + 1})
        assert s.get()['count'] == 6

    def test_update_with_lens_and_fn_does_focused_update(self):
        count_lens = key_lens('count')
        s = store({'count': 5, 'name': 'hello'})
        s.update(count_lens, lambda n: n * 2)
        assert s.get()['count'] == 10
        assert s.get()['name'] == 'hello'

    def test_update_does_not_mutate_previous_state(self):
        s = store({'count': 3})
        prev = s.get()
        s.update(lambda st: {**st, 'count': st['count'] + 10})
        assert prev['count'] == 3  # Previous dict untouched


class TestStoreSubscribe:
    """Test subscribe / unsubscribe."""

    def test_subscribe_called_on_set(self):
        s = store({'count': 0})
        calls = []
        s.subscribe(lambda st: calls.append(st))
        s.set({'count': 99})
        assert len(calls) == 1
        assert calls[0]['count'] == 99

    def test_subscribe_called_on_update(self):
        s = store({'count': 0})
        calls = []
        s.subscribe(lambda st: calls.append(st['count']))
        s.update(lambda st: {**st, 'count': 1})
        s.update(lambda st: {**st, 'count': 2})
        assert calls == [1, 2]

    def test_unsubscribe_stops_notifications(self):
        s = store({'count': 0})
        calls = []
        unsub = s.subscribe(lambda st: calls.append(st))
        s.set({'count': 1})
        unsub()
        s.set({'count': 2})
        s.set({'count': 3})
        assert len(calls) == 1

    def test_multiple_subscribers_each_notified(self):
        s = store({'v': 0})
        a_calls = []
        b_calls = []
        s.subscribe(lambda st: a_calls.append(st['v']))
        s.subscribe(lambda st: b_calls.append(st['v']))
        s.set({'v': 5})
        assert a_calls == [5]
        assert b_calls == [5]


class TestStoreSelect:
    """Test select (derived stream with deduplication)."""

    def test_select_get_returns_current_derived_value(self):
        s = store({'count': 5, 'name': 'x'})
        stream = s.select(lambda st: st['count'])
        assert stream.get() == 5

    def test_select_deduplicates_equal_values(self):
        s = store({'count': 0, 'other': 'a'})
        count_stream = s.select(lambda st: st['count'])
        emissions = []
        count_stream.subscribe(lambda v: emissions.append(v))
        s.set({'count': 0, 'other': 'b'})   # count unchanged — no emission
        s.set({'count': 1, 'other': 'b'})   # count changed — emission
        s.set({'count': 1, 'other': 'c'})   # count unchanged — no emission
        assert emissions == [1]

    def test_select_subscriber_receives_new_value(self):
        s = store({'x': 10})
        stream = s.select(lambda st: st['x'])
        received = []
        stream.subscribe(lambda v: received.append(v))
        s.set({'x': 99})
        assert received == [99]

    def test_select_unsubscribe_stops_emissions(self):
        s = store({'v': 0})
        stream = s.select(lambda st: st['v'])
        calls = []
        unsub = stream.subscribe(lambda v: calls.append(v))
        s.set({'v': 1})
        unsub()
        s.set({'v': 2})
        assert calls == [1]


class TestStoreTransaction:
    """Test transaction batching."""

    def test_transaction_produces_single_notification(self):
        s = store({'a': 0, 'b': 0})
        calls = []
        s.subscribe(lambda st: calls.append(dict(st)))
        s.transaction(lambda st: {**st, 'a': 1, 'b': 2})
        assert len(calls) == 1
        assert calls[0] == {'a': 1, 'b': 2}

    def test_transaction_updates_state_correctly(self):
        s = store({'x': 0})
        s.transaction(lambda st: {**st, 'x': 42})
        assert s.get()['x'] == 42


class TestStoreHistoryUndoRedo:
    """Test history, undo, and redo."""

    def test_history_returns_all_past_states(self):
        s = store({'v': 0})
        s.set({'v': 1})
        s.set({'v': 2})
        h = s.history()
        assert len(h) == 3
        assert [st['v'] for st in h] == [0, 1, 2]

    def test_undo_navigates_to_previous_state(self):
        s = store({'v': 0})
        s.set({'v': 1})
        s.set({'v': 2})
        s.undo()
        assert s.get()['v'] == 1

    def test_redo_navigates_forward_after_undo(self):
        s = store({'v': 0})
        s.set({'v': 1})
        s.set({'v': 2})
        s.undo()
        s.redo()
        assert s.get()['v'] == 2

    def test_undo_at_beginning_does_nothing(self):
        s = store({'v': 0})
        s.undo()
        assert s.get()['v'] == 0

    def test_redo_at_end_does_nothing(self):
        s = store({'v': 0})
        s.set({'v': 1})
        s.redo()  # nothing to redo
        assert s.get()['v'] == 1

    def test_set_after_undo_truncates_redo_history(self):
        s = store({'v': 0})
        s.set({'v': 1})
        s.set({'v': 2})
        s.undo()        # back to v=1
        s.set({'v': 99})  # branch — redo stack cleared
        s.redo()          # nothing to redo
        assert s.get()['v'] == 99
        assert len(s.history()) == 3

    def test_undo_notifies_subscribers(self):
        s = store({'v': 0})
        s.set({'v': 1})
        received = []
        s.subscribe(lambda st: received.append(st['v']))
        s.undo()
        assert received == [0]

    def test_redo_notifies_subscribers(self):
        s = store({'v': 0})
        s.set({'v': 5})
        s.undo()
        received = []
        s.subscribe(lambda st: received.append(st['v']))
        s.redo()
        assert received == [5]


class TestStoreComputed:
    """Test computed (cached derived values)."""

    def test_computed_returns_derived_value(self):
        s = store({'count': 4})
        doubled = s.computed('doubled', lambda st: st['count'] * 2)
        assert doubled() == 8

    def test_computed_is_cached_on_same_state(self):
        call_count = []
        s = store({'count': 4})
        double_fn = s.computed('double', lambda st: (call_count.append(1), st['count'] * 2)[1])
        double_fn()
        double_fn()
        double_fn()
        assert len(call_count) == 1

    def test_computed_recalculates_after_state_change(self):
        s = store({'count': 4})
        doubled = s.computed('doubled', lambda st: st['count'] * 2)
        v1 = doubled()
        s.set({'count': 10})
        v2 = doubled()
        assert v1 == 8
        assert v2 == 20

    def test_multiple_computed_values_coexist(self):
        s = store({'count': 3})
        doubled = s.computed('doubled', lambda st: st['count'] * 2)
        tripled = s.computed('tripled', lambda st: st['count'] * 3)
        assert doubled() == 6
        assert tripled() == 9


def test_concurrent_updates_are_serialized_none_is_lost():
    """Until 29 Nov 2026 the Python store had no lock: four threads each adding 1 twenty thousand times
    lost 9,600 to 17,900 of the 80,000 updates (SPEC: "concurrent updates are serialized")."""
    import threading
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        s = store(0)

        def work():
            for _ in range(5000):
                s.update(lambda n: n + 1)
        threads = [threading.Thread(target=work) for _ in range(4)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        assert s.get() == 20000
    finally:
        sys.setswitchinterval(old)


def test_max_history_keeps_the_newest_states():
    """The spec's configurable history size, missing in Python until 29 Nov 2026."""
    s = store(0, max_history=3)
    for i in range(1, 6):
        s.set(i)
    assert s.history() == [3, 4, 5]
    s.undo(); s.undo(); s.undo()
    assert s.get() == 3
    with pytest.raises(ValueError):
        store(0, max_history=0)


# ─── Found by a mutation sweep (29 Nov 2026): behaviour no test looked at ───

def test_setting_an_item_tells_the_subscribers_once_and_not_inside_a_transaction():
    s = store({'a': 0})
    seen = []
    s.subscribe(lambda state: seen.append(dict(state)))
    s['a'] = 1
    assert seen == [{'a': 1}]
    with s.transaction() as draft:
        s['b'] = 2          # an item set inside the transaction waits for its end
        assert seen == [{'a': 1}]
        draft['c'] = 3
    assert len(seen) == 2
