"""Tests for event-bus — Level 4"""

import asyncio
import importlib.util
import os
import sys

import pytest

# ─── Load module ──────────────────────────────────────────────────────────────

_here = os.path.dirname(os.path.abspath(__file__))

def _load_module(name, path):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_mod = _load_module('test_l4_event_bus', os.path.join(_here, '__init__.py'))
event_bus = _mod.event_bus
EventBus = _mod.EventBus
EventBusOptions = _mod.EventBusOptions
Event = _mod.Event


# ─── Tests ────────────────────────────────────────────────────────────────────

def test_publish_subscribe():
    """Basic pub/sub works."""
    received = []
    bus = event_bus()
    bus.subscribe('user.created', lambda e: received.append(e.payload))

    bus.publish('user.created', {'id': 1})
    assert len(received) == 1
    assert received[0] == {'id': 1}


def test_multiple_subscribers():
    """Multiple subscribers all receive the event."""
    counts = [0, 0]
    bus = event_bus()
    bus.subscribe('evt', lambda e: counts.__setitem__(0, counts[0] + 1))
    bus.subscribe('evt', lambda e: counts.__setitem__(1, counts[1] + 1))

    bus.publish('evt', 'data')
    assert counts == [1, 1]


def test_unsubscribe():
    """Unsubscribed handlers stop receiving events."""
    received = []
    bus = event_bus()
    unsub = bus.subscribe('evt', lambda e: received.append(e))

    bus.publish('evt', 'first')
    assert len(received) == 1

    unsub()
    bus.publish('evt', 'second')
    assert len(received) == 1


def test_subscribe_once():
    """subscribe_once only fires once."""
    received = []
    bus = event_bus()
    bus.subscribe_once('evt', lambda e: received.append(e.payload))

    bus.publish('evt', 'first')
    bus.publish('evt', 'second')
    assert len(received) == 1
    assert received[0] == 'first'


def test_wildcard_subscription():
    """Wildcard patterns match multiple topics."""
    received = []
    bus = event_bus()
    bus.subscribe('user.*', lambda e: received.append(e.topic))

    bus.publish('user.created', {})
    bus.publish('user.deleted', {})
    bus.publish('order.created', {})

    assert received == ['user.created', 'user.deleted']


def test_persistent_mode():
    """Persistent mode stores events."""
    bus = event_bus(EventBusOptions(persistent=True))

    bus.publish('t1', 'data1')
    bus.publish('t2', 'data2')
    bus.publish('t1', 'data3')

    h = bus.history('t1')
    assert len(h) == 2


def test_replay():
    """Replay re-emits historical events."""
    bus = event_bus(EventBusOptions(persistent=True))

    bus.publish('t1', 'data1')
    bus.publish('t1', 'data2')

    replayed = []
    bus.subscribe('t1', lambda e: replayed.append(e.payload))

    events = bus.replay('t1')
    assert len(events) == 2
    assert len(replayed) == 2


def test_topics():
    """topics() returns all published topic names."""
    bus = event_bus(EventBusOptions(persistent=True))

    bus.publish('a', None)
    bus.publish('b', None)
    bus.publish('a', None)

    topics = bus.topics()
    assert set(topics) == {'a', 'b'}


def test_dead_letter():
    """Failed handler sends to dead letter."""
    bus = event_bus(EventBusOptions(dead_letter=True))

    def bad_handler(event):
        raise ValueError('handler error')

    bus.subscribe('fail', bad_handler)
    bus.publish('fail', 'data')

    dl = bus.get_dead_letter()
    assert len(dl) == 1
    assert 'handler error' in dl[0]['error']


def test_history_with_limit():
    """History respects limit parameter."""
    bus = event_bus(EventBusOptions(persistent=True))

    for i in range(10):
        bus.publish('t', i)

    h = bus.history('t', limit=3)
    assert len(h) == 3


def test_event_structure():
    """Events have correct structure."""
    bus = event_bus(EventBusOptions(persistent=True))
    event = bus.publish('test', {'key': 'value'})

    assert event.topic == 'test'
    assert event.payload == {'key': 'value'}
    assert event.id
    assert event.timestamp > 0


@pytest.mark.asyncio
async def test_request_reply():
    """Request-reply pattern works."""
    bus = event_bus()

    def responder(event):
        return event.payload * 2

    bus.subscribe('double', responder)
    result = await bus.request('double', 5, timeout=1.0)
    assert result == 10


@pytest.mark.asyncio
async def test_request_reply_timeout():
    """Request-reply times out when no response."""
    bus = event_bus()

    with pytest.raises(TimeoutError):
        await bus.request('nobody', 'data', timeout=0.1)


def test_no_subscribers():
    """Publishing to a topic with no subscribers is a no-op."""
    bus = event_bus()
    event = bus.publish('empty', 'data')
    assert event.topic == 'empty'


def test_event_emission():
    """Bus emits meta-events."""
    published = []
    bus = event_bus()
    bus.on('publish', lambda e: published.append(e))

    bus.publish('test', 'data')
    assert len(published) == 1


def test_replay_with_time_range():
    """Replay can filter by time range."""
    import time
    bus = event_bus(EventBusOptions(persistent=True))

    bus.publish('t', 'before')
    t1 = time.time()
    bus.publish('t', 'during')
    t2 = time.time() + 0.001

    replayed = []
    bus.subscribe('t', lambda e: replayed.append(e.payload))

    events = bus.replay('t', from_ts=t1, to_ts=t2)
    # Should only get events within range
    assert len(events) >= 1


def test_history_all_topics():
    """History without topic returns all events."""
    bus = event_bus(EventBusOptions(persistent=True))
    bus.publish('a', 1)
    bus.publish('b', 2)

    h = bus.history()
    assert len(h) == 2


# ─── Found while writing the event bus's rules (29 Nov 2026, BUGS rows 255-263) ────

def test_a_plain_handler_is_tried_again_before_the_dead_letter():
    bus = event_bus(EventBusOptions(max_retries=3, dead_letter=True))
    tries = []
    def flaky(e):
        tries.append(e.payload)
        if len(tries) < 3:
            raise RuntimeError('not yet')
    bus.subscribe('t', flaky)
    bus.publish('t', 1)
    assert tries == [1, 1, 1] and bus.get_dead_letter() == []


def test_a_star_is_one_part_and_two_stars_one_part_or_more():
    bus = event_bus()
    one, many = [], []
    bus.subscribe('user.*', lambda e: one.append(e.topic))
    bus.subscribe('user.**', lambda e: many.append(e.topic))
    for t in ['user.a', 'user.a.b', 'user.', 'user', 'users.a']:
        bus.publish(t)
    assert one == ['user.a'] and many == ['user.a', 'user.a.b']


@pytest.mark.asyncio
async def test_async_deliveries_keep_the_order_published_even_with_a_retry():
    bus = event_bus(EventBusOptions(max_retries=2))
    got, failed_once = [], []
    async def h(e):
        if e.payload == 1 and not failed_once:
            failed_once.append(1)
            await asyncio.sleep(0.01)
            raise RuntimeError('first try')
        got.append(e.payload)
    bus.subscribe('t', h)
    bus.publish('t', 1)
    bus.publish('t', 2)
    await bus.flush()
    assert got == [1, 2]


def test_replay_tries_again_and_dead_letters():
    bus = event_bus(EventBusOptions(persistent=True, max_retries=1, dead_letter=True))
    bus.publish('t', 1)
    bus.subscribe('t', lambda e: (_ for _ in ()).throw(RuntimeError('always')))
    bus.replay('t')
    assert len(bus.get_dead_letter()) == 1


# ─── Found by a mutation sweep (29 Nov 2026): behaviour no test looked at ───

@pytest.mark.asyncio
async def test_an_async_handler_runs_once_per_event():
    calls = []
    bus = event_bus(EventBusOptions(max_retries=2))

    def handler(e):  # counted when called, not when its work runs
        calls.append(e.payload)
        return asyncio.sleep(0)

    bus.subscribe('t', handler)
    bus.publish('t', 1)
    await asyncio.sleep(0.05)
    assert calls == [1]


def test_replay_from_a_time_includes_the_event_at_that_time():
    bus = event_bus(EventBusOptions(persistent=True))
    e = bus.publish('t', 'x')
    seen = []
    bus.subscribe('t', lambda ev: seen.append(ev.payload))
    assert [r.payload for r in bus.replay('t', from_ts=e.timestamp, to_ts=e.timestamp)] == ['x'] and seen == ['x']


class TestPublishDoesNotWait:
    """Decision 6, 30 Nov 2026 (BUGS row 264): with an event loop running, a plain handler runs
    after publish has returned, as the spec says; with none it runs in publish, the only place it can."""

    @pytest.mark.asyncio
    async def test_a_plain_handler_runs_after_publish_returns(self):
        bus, seen = event_bus(), []
        bus.subscribe('t', lambda e: seen.append(e.payload))
        bus.publish('t', 1)
        assert seen == []          # publish did not wait
        await bus.settle()
        assert seen == [1]
        bus.publish('t', 2)
        bus.publish('t', 3)
        await bus.settle()
        assert seen == [1, 2, 3]   # in the order published

    def test_with_no_event_loop_a_plain_handler_runs_in_publish(self):
        bus, seen = event_bus(), []
        bus.subscribe('t', lambda e: seen.append(e.payload))
        bus.publish('t', 1)
        assert seen == [1]

    @pytest.mark.asyncio
    async def test_settle_does_not_wait_for_async_handlers(self):
        bus, gate, seen = event_bus(), asyncio.Event(), []

        async def slow(e):
            await gate.wait()
            seen.append('slow')
        bus.subscribe('t', slow)
        bus.subscribe('t', lambda e: seen.append('plain'))
        bus.publish('t')
        await asyncio.wait_for(bus.settle(), 2)
        assert seen == ['plain']
        gate.set()
        await bus.flush()
        assert seen == ['plain', 'slow']


@pytest.mark.asyncio
async def test_a_request_is_answered_on_its_reply_topic():
    """Decision 14, 30 Nov 2026: one way to answer in every language, the reply topic."""
    bus = event_bus()

    def handler(e):
        bus.reply(e, e.payload * 2)        # returns None: the answer goes to the reply topic
    bus.subscribe('double', handler)
    assert await bus.request('double', 21, timeout=1.0) == 42
    with pytest.raises(ValueError):
        bus.reply(bus.publish('plain', 1), 'x')   # an event that is not a request has no reply topic
    with pytest.raises(TimeoutError):
        bus.subscribe('silent', lambda e: None)
        await bus.request('silent', 1, timeout=0.05)


@pytest.mark.asyncio
async def test_a_reply_wins_over_a_return_value():
    """6 Dec 2026: any handler's return value became the answer at once, ahead of the handler that
    called reply, so a logger subscribed to `**` whose lambda returned a number answered requests."""
    bus = event_bus()
    log = []
    bus.subscribe('**', lambda e: log.append(e.topic) or len(log))   # a logger that returns a number
    bus.subscribe('q', lambda e: bus.reply(e, 'real answer'))
    assert await bus.request('q', 1, timeout=1.0) == 'real answer'
    assert log[0] == 'q'

    # the same with the replier first, and with one that both replies and returns something else
    bus2 = event_bus()
    bus2.subscribe('q', lambda e: bus2.reply(e, 'replied') or 'returned')
    bus2.subscribe('q', lambda e: 'another')
    assert await bus2.request('q', 1, timeout=1.0) == 'replied'


@pytest.mark.asyncio
async def test_a_return_value_answers_only_when_nobody_replies():
    """The older way still works: with no reply, the first return value that is not None, taking a
    handler subscribed to exactly the topic before one subscribed to a pattern (6 Dec 2026)."""
    bus = event_bus()
    bus.subscribe('**', lambda e: 'from the logger')
    bus.subscribe('q', lambda e: None)
    bus.subscribe('q', lambda e: 'by return')
    bus.subscribe('q', lambda e: 'second')
    assert await bus.request('q', 1, timeout=1.0) == 'by return'
    wild = event_bus()
    wild.subscribe('q.*', lambda e: e.payload * 2)
    assert await wild.request('q.double', 21, timeout=1.0) == 42

    async def slow(e):
        await asyncio.sleep(0.01)
        return 'async return'
    late = event_bus()
    late.subscribe('q', slow)
    assert await late.request('q', 1, timeout=1.0) == 'async return'


def test_a_pattern_of_many_double_stars_is_matched_without_trying_every_split():
    """6 Dec 2026: ten `**` against a topic of 26 parts that did not match took 2.4 seconds."""
    import time
    bus = event_bus()
    pattern, topic = '.'.join(['**'] * 10) + '.x', '.'.join(['a'] * 26)
    t0 = time.perf_counter()
    assert bus._matches(pattern, topic) is False and bus._matches(pattern, topic + '.x') is True
    assert time.perf_counter() - t0 < 0.5
    cases = [('user.*', 'user.created', True), ('user.*', 'user.a.b', False), ('user.*', 'user.', False),
             ('user.**', 'user.a.b', True), ('user.**', 'user', False), ('user.**', 'user..b', False),
             ('**', 'a', True), ('*', 'a.b', False), ('a.**.z', 'a.z', False), ('a.**.z', 'a.b.c.z', True),
             ('**.z', 'a.b.z', True), ('**.**', 'a', False), ('**.**', 'a.b', True), ('', '', True), ('a', '', False)]
    for p, t, want in cases:
        assert bus._matches(p, t) is want, (p, t)
