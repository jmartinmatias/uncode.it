"""Added 29 Nov 2026. The emitter's rule (level 2, proved in Lean on a model): unsubscribing touches
no one else, and doing it twice changes nothing more. Until this day the store's unsubscribe removed the
first entry holding the same function, so with one function subscribed twice, calling one unsubscribe
twice removed both. The same in the queue's consume."""

import importlib.util
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_unsub_store', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)


def test_store_subscribe():
    s = _mod.store({'n': 0})
    calls = []
    f = lambda st: calls.append(st)  # noqa: E731
    unsub = s.subscribe(f)
    s.subscribe(f)
    unsub()
    unsub()
    s.set({'n': 1})
    assert len(calls) == 1


def test_selected_stream_subscribe():
    s = _mod.store({'n': 0})
    d = s.select(lambda st: st['n'])
    calls = []
    f = lambda v: calls.append(v)  # noqa: E731
    unsub = d.subscribe(f)
    d.subscribe(f)
    unsub()
    unsub()
    s.set({'n': 1})
    assert calls == [1]


def test_a_subscriber_that_raises_does_not_stop_the_others_or_the_set():
    # Added 29 Nov 2026, as in Go.
    s = _mod.store({'n': 0})
    calls, derived = [], []

    def bad(_):
        raise RuntimeError('subscriber fault')

    s.subscribe(bad)
    s.subscribe(lambda st: calls.append(st))
    d = s.select(lambda st: st['n'])
    d.subscribe(bad)
    d.subscribe(lambda v: derived.append(v))
    s.set({'n': 1})
    assert len(calls) == 1 and derived == [1] and s.get() == {'n': 1}
