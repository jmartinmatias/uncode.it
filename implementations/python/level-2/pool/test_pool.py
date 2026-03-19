"""Tests for pool — Resource Pooling."""

import asyncio
import threading
import time

from . import (
    Pool, AsyncPool, PoolOptions, PoolError, PoolTimeoutError,
    pool, acquire, release,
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
