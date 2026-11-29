"""Added 29 Nov 2026. SPEC: "Thread-safe: concurrent get/set handled correctly". With no lock, two
threads moving entries in the LRU list at once left it disagreeing with the map. The race is rare
on its own under CPython's lock, so the test lets other threads run at a point where a switch can
happen anyway (inside the list update), which made 5 of 10 trials end corrupted before the fix."""

import importlib.util
import os
import random
import sys
import threading
import time

_here = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('test_threads_cache', os.path.join(_here, '__init__.py'))
_mod = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = _mod
_spec.loader.exec_module(_mod)


def _consistent(c):
    forward, node = [], c._head
    while node is not None and len(forward) < 100:
        forward.append(node.key)
        node = node.next
    backward, node = [], c._tail
    while node is not None and len(backward) < 100:
        backward.append(node.key)
        node = node.prev
    return forward == backward[::-1] and sorted(forward) == sorted(c._map)


def test_threads_keep_the_lru_list_and_the_map_in_agreement(monkeypatch):
    real = _mod.Cache._remove_from_list

    def with_a_switch(self, node):
        time.sleep(0)  # another thread may run here, as it may at any point
        real(self, node)

    monkeypatch.setattr(_mod.Cache, '_remove_from_list', with_a_switch)
    for trial in range(4):
        c = _mod.Cache(max_size=4)
        errors = []

        def work(seed):
            r = random.Random(seed)
            try:
                for i in range(1000):
                    k, x = r.randrange(8), r.random()
                    if x < 0.45:
                        c.set(k, i)
                    elif x < 0.9:
                        c.get(k)
                    else:
                        c.delete(k)
            except Exception as e:  # noqa: BLE001
                errors.append(e)

        threads = [threading.Thread(target=work, args=(trial * 10 + s,)) for s in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert not errors and c.size() <= 4 and _consistent(c), f'trial {trial}'


def test_on_evict_hears_each_entry_the_size_limit_pushes_out():
    # Added 29 Nov 2026: the spec's onEvict option, which TypeScript and Go had.
    evicted = []
    c = _mod.Cache(max_size=1, on_evict=lambda k, v: evicted.append((k, v)))
    c.set('a', 1)
    c.set('b', 2)
    assert evicted == [('a', 1)]
