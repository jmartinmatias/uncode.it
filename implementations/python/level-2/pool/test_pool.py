"""Tests for pool — Resource Pooling."""

import asyncio
import threading
import time

from . import (
    Pool, AsyncPool, PoolOptions, PoolError, PoolTimeoutError,
    pool,
)


def _counter_factory():
    """Simple factory that returns incrementing integers."""
    if not hasattr(_counter_factory, '_n'):
        _counter_factory._n = 0
    _counter_factory._n += 1
    return _counter_factory._n


def setup_function():
    _counter_factory._n = 0


# ── Sync Pool ────────────────────────────────────────────────────────────


def test_acquire_and_release():
    p = pool(lambda: "resource", {"size": 2, "min_size": 0})
    r = p.acquire()
    assert r == "resource"
    p.release(r)
    p.close()


def test_pool_limits_size():
    created = []
    p = pool(lambda: (created.append(1), len(created))[-1], {"size": 2, "min_size": 0})
    r1 = p.acquire()
    r2 = p.acquire()
    assert len(created) == 2
    p.release(r1)
    p.release(r2)
    p.close()


def test_acquire_timeout():
    p = pool(lambda: "x", {"size": 1, "min_size": 0, "timeout": 0.1})
    r = p.acquire()
    try:
        p.acquire(timeout=0.05)
        assert False, "Should have raised"
    except PoolTimeoutError:
        pass
    p.release(r)
    p.close()


def test_acquire_waits_for_release():
    p = pool(lambda: "x", {"size": 1, "min_size": 0})
    r = p.acquire()
    released = []

    def releaser():
        time.sleep(0.05)
        p.release(r)
        released.append(True)

    t = threading.Thread(target=releaser)
    t.start()
    r2 = p.acquire(timeout=1.0)
    t.join()
    assert r2 == "x"
    assert released
    p.release(r2)
    p.close()


def test_context_manager():
    p = pool(lambda: "ctx", {"size": 2, "min_size": 0})
    with p.acquire_context() as r:
        assert r == "ctx"
    stats = p.get_stats()
    assert stats["in_use"] == 0
    assert stats["available"] == 1
    p.close()


def test_close_destroys_available():
    destroyed = []
    opts = {"size": 2, "min_size": 2, "on_destroy": lambda r: destroyed.append(r)}
    p = pool(lambda: "d", opts)
    p.close()
    assert len(destroyed) == 2


def test_release_unknown_resource_raises():
    p = pool(lambda: "x", {"size": 2, "min_size": 0})
    try:
        p.release("unknown")
        assert False, "Should have raised"
    except PoolError:
        pass
    p.close()


def test_acquire_on_closed_pool_raises():
    p = pool(lambda: "x", {"size": 2, "min_size": 0})
    p.close()
    try:
        p.acquire()
        assert False, "Should have raised"
    except PoolError:
        pass


def test_get_stats():
    p = pool(lambda: "s", {"size": 3, "min_size": 1})
    stats = p.get_stats()
    assert stats["size"] == 3
    assert stats["min_size"] == 1
    assert stats["available"] == 1
    assert stats["in_use"] == 0
    assert stats["closed"] is False
    p.close()


def test_callbacks():
    events = []
    opts = {
        "size": 2,
        "min_size": 0,
        "on_create": lambda r: events.append(("create", r)),
        "on_acquire": lambda r: events.append(("acquire", r)),
        "on_release": lambda r: events.append(("release", r)),
        "on_destroy": lambda r: events.append(("destroy", r)),
    }
    p = pool(lambda: "cb", opts)
    r = p.acquire()
    p.release(r)
    p.close()
    types = [e[0] for e in events]
    assert "create" in types
    assert "acquire" in types
    assert "release" in types


def test_pool_as_context_manager():
    with pool(lambda: "pm", {"size": 1, "min_size": 0}) as p:
        r = p.acquire()
        p.release(r)
    assert p._closed


def test_min_size_eager_creation():
    created = []
    p = pool(lambda: (created.append(1), len(created))[-1], {"size": 5, "min_size": 3})
    assert len(created) == 3
    p.close()


# ── Async Pool ───────────────────────────────────────────────────────────


def test_async_acquire_and_release():
    async def _test():
        ap = AsyncPool(lambda: "async_r", PoolOptions(size=2, min_size=0))
        r = await ap.acquire()
        assert r == "async_r"
        await ap.release(r)
        await ap.close()

    asyncio.run(_test())


def test_async_pool_limits_size():
    async def _test():
        created = []
        ap = AsyncPool(lambda: (created.append(1), len(created))[-1], PoolOptions(size=2, min_size=0))
        r1 = await ap.acquire()
        r2 = await ap.acquire()
        assert len(created) == 2
        await ap.release(r1)
        await ap.release(r2)
        await ap.close()

    asyncio.run(_test())


def test_async_acquire_timeout():
    async def _test():
        ap = AsyncPool(lambda: "x", PoolOptions(size=1, min_size=0, timeout=0.1))
        r = await ap.acquire()
        try:
            await ap.acquire(timeout=0.05)
            assert False, "Should have raised"
        except PoolTimeoutError:
            pass
        await ap.release(r)
        await ap.close()

    asyncio.run(_test())


passed = failed = 0
for name, obj in list(globals().items()):
    if name.startswith("test_") and callable(obj):
        try:
            obj()
            passed += 1
        except Exception as e:
            failed += 1
            print(f"FAIL: {name}: {e}")

print(f"\npool: {passed} passed, {failed} failed")
assert failed == 0, f"{failed} tests failed"


# Rules proved in Lean (pool section of proofs/lean/Uncode/Level2.lean), about a model.
# These tests hold this code to them.

def _counted(size, **kw):
    made = []

    def create():
        made.append(object())
        return made[-1]

    return Pool(create, PoolOptions(size=size, min_size=0, **kw)), made


def test_rule_never_more_resources_than_the_size_however_many_ask_at_once():
    for size in (1, 2, 3):
        p, made = _counted(size, timeout=0.05)
        got, errors = [], []

        def ask():
            try:
                got.append(p.acquire())
            except PoolTimeoutError as e:
                errors.append(e)

        threads = [threading.Thread(target=ask) for _ in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        assert len(made) == size and len(got) == size and len(errors) == 6 - size
        assert len({id(r) for r in got}) == size  # no resource handed to two holders


def test_rule_an_idle_resource_is_reused_and_none_is_made():
    p, made = _counted(3)
    a = p.acquire()
    p.release(a)
    assert p.acquire() is a
    assert len(made) == 1


def test_rule_a_full_pool_waits_and_is_served_by_the_next_release():
    p, made = _counted(1, timeout=1)
    a = p.acquire()
    served = []
    t = threading.Thread(target=lambda: served.append(p.acquire()))
    t.start()
    time.sleep(0.03)
    assert served == [] and len(made) == 1
    p.release(a)
    t.join(1)
    assert served == [a] and len(made) == 1


def test_rule_giving_back_what_is_not_out_is_refused():
    p, made = _counted(1)
    a = p.acquire()
    p.release(a)
    for extra in (a, object()):
        try:
            p.release(extra)
            assert False, "an extra release was accepted"
        except PoolError:
            pass
    assert p.acquire() is a and len(made) == 1


def test_rule_released_after_close_is_destroyed_not_dropped():
    destroyed = []
    p = Pool(object, PoolOptions(size=1, min_size=0, on_destroy=destroyed.append))
    r = p.acquire()
    p.close()
    p.release(r)
    assert destroyed == [r]


def test_rule_async_pool_follows_the_same_rules():
    async def main():
        made = []

        async def create():
            await asyncio.sleep(0.002)
            made.append(object())
            return made[-1]

        p = AsyncPool(lambda: create(), PoolOptions(size=2, min_size=0, timeout=0.05))
        start = time.monotonic()
        a = await p.acquire()
        b = await p.acquire()
        # Until 24 Nov 2026 each of these first waited 0.1 s for an idle resource.
        assert time.monotonic() - start < 0.15  # the old wait was 0.1 s each, 0.2 s for two (was 0.08: too tight)
        results = await asyncio.gather(*(p.acquire() for _ in range(3)), return_exceptions=True)
        assert all(isinstance(r, PoolTimeoutError) for r in results) and len(made) == 2

        waiter = asyncio.ensure_future(p.acquire(timeout=1))
        await asyncio.sleep(0.01)
        assert not waiter.done()
        await p.release(a)
        assert await waiter is a  # the one given back goes to whoever waits
        await p.release(a)
        assert await p.acquire() is a and len(made) == 2  # an idle one is reused
        destroyed = []
        p.options.on_destroy = destroyed.append
        await p.close()
        await p.release(b)
        assert b in destroyed

    asyncio.run(main())


def test_rule_after_close_and_all_back_everything_made_was_destroyed_once():
    made, destroyed = [], []

    def create():
        made.append(object())
        return made[-1]

    p = Pool(create, PoolOptions(size=3, min_size=0, on_destroy=destroyed.append))
    a, b, c = p.acquire(), p.acquire(), p.acquire()
    p.release(a)  # one idle, two out
    p.close()
    assert destroyed == [a]  # close destroys the idle one
    try:
        p.acquire()
        assert False, "a closed pool handed out a resource"
    except PoolError:
        pass
    p.release(b)
    p.release(c)
    assert len(made) == 3 and len(destroyed) == 3  # each exactly once
    assert {id(x) for x in destroyed} == {id(x) for x in made}
    p.release(b)  # given back a second time: not destroyed a second time
    assert len(destroyed) == 3 and p.get_stats()['available'] == 0


def test_rule_async_after_close_and_all_back_everything_made_was_destroyed_once():
    async def main():
        made, destroyed = [], []

        def create():
            made.append(object())
            return made[-1]

        p = AsyncPool(create, PoolOptions(size=3, min_size=0, on_destroy=destroyed.append))
        a, b, c = await p.acquire(), await p.acquire(), await p.acquire()
        await p.release(a)
        await p.close()
        assert destroyed == [a]
        await p.release(b)
        await p.release(c)
        assert len(made) == 3 and len(destroyed) == 3
        assert {id(x) for x in destroyed} == {id(x) for x in made}

    asyncio.run(main())
