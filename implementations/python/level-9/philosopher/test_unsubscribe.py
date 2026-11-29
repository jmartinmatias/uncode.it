"""Added 29 Nov 2026. The emitter's rule (level 2, proved in Lean on a model): unsubscribing touches
no one else, and doing it twice changes nothing more. This brick keeps its own list of handlers; until
this day its unsubscribe removed the first entry holding the same function, so with one function
subscribed twice, calling one unsubscribe twice removed both."""

import importlib.util
import os
import sys

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_unsub_philosopher', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)


def test_one_unsubscribe_called_twice_leaves_the_other_subscription():
    obj = _mod.philosopher()
    calls = []
    f = lambda data: calls.append(data)  # noqa: E731
    unsub = obj.on('x', f)
    obj.on('x', f)
    unsub()
    unsub()
    obj._emit('x', {})
    assert len(calls) == 1


def test_a_listener_that_raises_does_not_stop_the_others():
    # Added 29 Nov 2026: the emitter's scenario "a handler that throws does not stop the others", as in Go.
    obj = _mod.philosopher()
    calls = []

    def bad(data):
        raise RuntimeError('listener fault')

    obj.on('x', bad)
    obj.on('x', lambda data: calls.append(data))
    obj._emit('x', {})
    assert len(calls) == 1


def test_a_listener_that_unsubscribes_itself_does_not_make_the_next_one_skipped():
    obj = _mod.philosopher()
    calls = []
    holder = {}
    holder['u'] = obj.on('x', lambda data: holder['u']())
    obj.on('x', lambda data: calls.append(data))
    obj._emit('x', {})
    assert len(calls) == 1
