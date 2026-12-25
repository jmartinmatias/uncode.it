"""Tests for pool — Resource Pooling."""

import asyncio
import sys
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


# Found on 25 Dec 2026 by running the Lean definitions beside this code (scripts/pool_diff.py).

def _in_line(p, **kw):
    """A thread that asks and has to wait; returns when it stands in line."""
    got = []

    def ask():
        try:
            got.append(p.acquire(**kw))
        except PoolError as e:
            got.append(e)

    t = threading.Thread(target=ask, daemon=True)
    t.start()
    while t.is_alive():
        frame = sys._current_frames().get(t.ident)
        if frame is not None and frame.f_code.co_name == "wait":
            return t, got
        time.sleep(0.001)
    assert False, "it did not have to wait"


def test_rule_given_back_goes_to_the_first_in_line_not_to_whoever_asks_next():
    # Before: whoever gave a resource back and asked again at once got it back, and those in line
    # waited until their time ran out.
    p, made = _counted(1, timeout=30)
    a = p.acquire()
    first, got_first = _in_line(p)
    second, got_second = _in_line(p)
    with p._lock:  # nobody in line gets a turn in between
        p.release(a)
        try:
            p.acquire(timeout=0.02)
            assert False, "a newcomer got what was given back while others stood in line"
        except PoolTimeoutError:
            pass
    first.join(10)
    assert got_first == [a] and got_second == []
    p.release(a)
    second.join(10)
    assert got_second == [a] and len(made) == 1


def test_rule_async_given_back_goes_to_the_first_in_line_not_to_whoever_asks_next():
    async def main():
        p = AsyncPool(object, PoolOptions(size=1, timeout=30))
        a = await p.acquire()
        line = [asyncio.ensure_future(p.acquire()) for _ in range(2)]
        for _ in range(10):
            await asyncio.sleep(0)
        await p.release(a)
        try:
            await p.acquire(timeout=0.02)
            assert False, "a newcomer got what was given back while others stood in line"
        except PoolTimeoutError:
            pass
        assert line[0].done() and not line[1].done()
        await p.release(await line[0])
        assert await line[1] is a and p._total_created == 1

    asyncio.run(main())


def test_rule_a_closed_pool_makes_nothing_for_those_still_in_line():
    # Before: when the time of one in line ran out after the closing, and there was room again, the
    # closed pool made a new resource and handed it out.
    p, made = _counted(1)
    a = p.acquire()
    t, got = _in_line(p, timeout=0.1)
    p.close()
    p.release(a)
    t.join(10)
    assert len(got) == 1 and isinstance(got[0], PoolError)
    stats = p.get_stats()
    assert len(made) == 1 and stats["in_use"] == 0 and stats["total_destroyed"] == 1


def test_rule_given_back_and_closed_at_once_the_first_in_line_has_it_and_none_is_made():
    # Before: the one given back was destroyed by the closing, and the closed pool made another.
    p, made = _counted(1, timeout=30)
    a = p.acquire()
    t, got = _in_line(p)
    with p._lock:
        p.release(a)
        p.close()
    t.join(10)
    assert got == [a] and len(made) == 1
    p.release(a)
    assert p.get_stats()["total_destroyed"] == 1

    async def main():
        ap = AsyncPool(object, PoolOptions(size=1, timeout=30))
        b = await ap.acquire()
        waiter = asyncio.ensure_future(ap.acquire())
        for _ in range(10):
            await asyncio.sleep(0)
        await ap.release(b)
        await ap.close()
        assert await waiter is b and ap._total_created == 1
        await ap.release(b)
        assert ap._total_destroyed == 1

    asyncio.run(main())


def test_rule_a_closing_that_comes_first_counts_for_those_already_at_the_door():
    # Both looked whether the pool was closed before they had its lock, and not again after: one given
    # back was then kept by a closed pool, and one was made by it.
    for held in (True, False):
        destroyed = []
        p = Pool(object, PoolOptions(size=1, min_size=0, on_destroy=destroyed.append))
        r = p.acquire() if held else None
        refused = []

        def at_the_door():
            try:
                p.release(r) if held else p.acquire()
            except PoolError as e:
                refused.append(e)

        t = threading.Thread(target=at_the_door, daemon=True)
        with p._lock:
            t.start()
            time.sleep(0.05)  # time to come to the lock; coming later proves nothing, but breaks nothing
            p.close()
        t.join(10)
        stats = p.get_stats()
        assert stats["available"] == 0 and stats["in_use"] == 0
        assert (destroyed == [r]) if held else (len(refused) == 1 and stats["total_created"] == 0)


def test_rule_async_one_already_at_the_lock_when_the_pool_closes_is_refused():
    # Before: whoever had come to the lock before the closing had the closed pool make one.
    async def main():
        made = []

        async def create():
            await asyncio.sleep(0.01)
            made.append(object())
            return made[-1]

        p = AsyncPool(create, PoolOptions(size=2))
        first = asyncio.ensure_future(p.acquire())  # holds the lock while one is made
        await asyncio.sleep(0)
        closing = asyncio.ensure_future(p.close())
        second = asyncio.ensure_future(p.acquire())
        answers = await asyncio.gather(first, closing, second, return_exceptions=True)
        assert answers[0] is made[0] and isinstance(answers[2], PoolError) and len(made) == 1

    asyncio.run(main())


def test_a_limit_of_zero_means_do_not_wait():
    # Before: 0 was read as "not given", and the pool's own limit counted (30 s by default).
    p, _ = _counted(1, timeout=3600)
    a = p.acquire()
    t = threading.Thread(target=lambda: _gives_up(p), daemon=True)
    t.start()
    t.join(5)
    assert not t.is_alive()
    p.release(a)
    assert p.acquire(timeout=0) is a  # one that lies idle is handed over all the same


def _gives_up(p):
    try:
        p.acquire(timeout=0)
        assert False, "a full pool handed one out"
    except PoolTimeoutError:
        pass


def test_async_one_who_is_cancelled_with_a_resource_in_hand_loses_none():
    async def main():
        p = AsyncPool(object, PoolOptions(size=1, timeout=30))
        a = await p.acquire()
        line = [asyncio.ensure_future(p.acquire()) for _ in range(3)]
        for _ in range(10):
            await asyncio.sleep(0)
        line[1].cancel()  # gives up while in line
        await p.release(a)
        line[0].cancel()  # was just handed it, and has not had a turn since
        assert await line[2] is a
        assert all(w.cancelled() for w in line[:2])
        await p.release(a)
        assert p._available.qsize() == 1 and not p._in_use

    asyncio.run(main())


def test_async_one_whose_time_has_just_run_out_is_passed_over():
    async def main():
        for turns in range(5):  # so many turns of the loop between the end of its time and the release
            p = AsyncPool(object, PoolOptions(size=1, timeout=30))
            a = await p.acquire()
            line = [asyncio.ensure_future(p.acquire(timeout=0.001)), asyncio.ensure_future(p.acquire())]
            for _ in range(3):
                await asyncio.sleep(0)
            time.sleep(0.005)  # its time runs out while nobody has a turn
            for _ in range(turns):
                await asyncio.sleep(0)
            await p.release(a)
            first = (await asyncio.gather(line[0], return_exceptions=True))[0]
            if first is a:  # the release came first
                await p.release(a)
            else:
                assert isinstance(first, PoolTimeoutError)
            assert await line[1] is a and not p._line

    asyncio.run(main())


def test_several_too_old_when_given_back_make_room_for_several_in_line():
    p, made = _counted(2, timeout=30, max_idle_time=-1)  # each is destroyed when it comes back
    a, b = p.acquire(), p.acquire()
    t1, got1 = _in_line(p)
    t2, got2 = _in_line(p)
    with p._lock:
        p.release(a)
        p.release(b)
    t1.join(10)
    t2.join(10)
    assert len(got1 + got2) == 2 and len(made) == 4 and p.get_stats()["in_use"] == 2


def test_rule_one_too_old_and_one_good_given_back_at_once_serve_two_in_line():
    # The first in line was called to the room the old one left, then handed the good one; the next has
    # to hear of the room, or waits while there is some.
    for min_size in (0, 2):
        p = Pool(object, PoolOptions(size=2, min_size=min_size, timeout=30, max_idle_time=-1))
        a, b = p.acquire(), p.acquire()
        t1, got1 = _in_line(p)
        t2, got2 = _in_line(p)
        with p._lock:
            p.release(a)  # too old: destroyed
            p.options.max_idle_time = 300
            p.release(b)
        t1.join(5)
        t2.join(5)
        assert len(got1) == len(got2) == 1 and p.get_stats()["in_use"] == 2


def test_when_making_one_fails_the_next_in_line_has_a_try():
    fail = []

    def create():
        if fail:
            raise ValueError(fail.pop())
        return object()

    p = Pool(create, PoolOptions(size=1, min_size=0, timeout=30, max_idle_time=-1))
    a = p.acquire()
    t1, got1 = _in_line(p)
    t2, got2 = _in_line(p)
    fail.append("no")
    p.release(a)  # too old: destroyed, and the first in line has to make one
    t1.join(10)
    t2.join(10)
    assert isinstance(got1[0], PoolError) and not isinstance(got2[0], PoolError)


def test_when_making_a_new_one_fails_on_release_the_first_in_line_has_a_try():
    # Before: one too old was destroyed when it came back, making another in its place failed, and
    # nobody told those in line that there was room. They waited until their limit ran out.
    fail = []

    def create():
        if fail:
            raise ValueError(fail.pop())
        return object()

    p = Pool(create, PoolOptions(size=1, min_size=1, timeout=30, max_idle_time=-1))
    a = p.acquire()
    t, got = _in_line(p)
    fail.append("no")
    try:
        p.release(a)
        assert False, "the failure was swallowed"
    except PoolError:
        pass
    t.join(5)
    assert len(got) == 1 and not isinstance(got[0], PoolError)


def test_rule_async_close_destroys_every_idle_one_though_one_fails_to_go():
    # Before: the first that failed ended the closing, and the others were never destroyed.
    async def main():
        destroyed = []

        def on_destroy(r):
            destroyed.append(r)
            if len(destroyed) == 1:
                raise OSError("bad")

        p = AsyncPool(object, PoolOptions(size=3, on_destroy=on_destroy))
        held = [await p.acquire() for _ in range(3)]
        for r in held:
            await p.release(r)
        try:
            await p.close()
            assert False, "the failure was swallowed"
        except OSError:
            pass
        assert len(destroyed) == 3 and p._available.empty()

    asyncio.run(main())
