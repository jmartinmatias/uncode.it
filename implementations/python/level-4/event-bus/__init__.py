"""
event-bus — Level 4 Primitive

Pub/sub event system with topics, persistence, replay, dead-letter,
and request-reply pattern. The "nervous system" organ.

Composes from L3: queue, store, worker
Composes from L2: emitter, result
"""

from __future__ import annotations

import asyncio
import contextvars
import inspect
import importlib.util
import os
import sys
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from typing import (
    Any, Callable, Deque, Dict, List, Optional,
)

# ─── Module loader ────────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_l3 = os.path.normpath(os.path.join(_here, '..', '..', 'level-3'))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# ─── L3 imports ───────────────────────────────────────────────────────────────

_queue_mod = _load_module('l4_eb_queue', os.path.join(_l3, 'queue', '__init__.py'))
_store_mod = _load_module('l4_eb_store', os.path.join(_l3, 'store', '__init__.py'))
Store = _store_mod.Store
_worker_mod = _load_module('l4_eb_worker', os.path.join(_l3, 'worker', '__init__.py'))

# ─── L2 imports ───────────────────────────────────────────────────────────────

_emitter_mod = _load_module('l4_eb_emitter', os.path.join(_l2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter

_result_mod = _load_module('l4_eb_result', os.path.join(_l2, 'result', '__init__.py'))
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err

# ─── Data types ───────────────────────────────────────────────────────────────

@dataclass(frozen=True)  # every subscription and the history hold this one object (25 Dec 2026)
class Event:
    topic: str
    payload: Any
    timestamp: float = field(default_factory=time.time)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    # For a request: the topic to publish the answer to (added 30 Nov 2026, as in TypeScript and Go).
    reply_topic: Optional[str] = None


@dataclass
class EventBusOptions:
    persistent: bool = False
    max_retries: int = 3
    dead_letter: bool = True
    max_history: int = 10000


# ─── Subscription ─────────────────────────────────────────────────────────────

def _match_parts(ps: List[str], ts: List[str]) -> bool:
    """Do the pattern's parts match the topic's parts? Worked out from the ends backwards, one row of
    answers per pattern part, so the work is the two lengths multiplied. (6 Dec 2026: this tried
    every way of sharing the parts out among the `**`s, one after another: ten `**` against a
    topic of 26 parts that did not match took 2.4 seconds. The answers are the same.)"""
    m = len(ts)
    # row[j]: do the pattern parts from here on match the topic parts from j on?
    row = [False] * m + [True]
    for p in reversed(ps):
        above, row = row, [False] * (m + 1)
        for j in range(m - 1, -1, -1):
            x = ts[j]
            if p == '**':
                row[j] = x != '' and (above[j + 1] or row[j + 1])
            elif p == '*':
                row[j] = x != '' and above[j + 1]
            else:
                row[j] = p == x and above[j + 1]
    return row[0]


@dataclass
class _Subscription:
    topic_pattern: str
    handler: Callable
    once: bool = False
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    pending: Optional[Any] = None  # the last async delivery to this subscription


def _being_cancelled(e: BaseException) -> bool:
    """True when this task itself is being cancelled, not something its handler waited for."""
    cancelling = getattr(asyncio.current_task(), 'cancelling', None)  # Python 3.11 on; before, no telling
    return isinstance(e, asyncio.CancelledError) and (cancelling is None or cancelling() > 0)


# The subscriptions whose handlers wait for the request being made now (a handler may make a request, whose
# handler may make another). A request must not wait for those in turn.
_waiting_for_this: contextvars.ContextVar = contextvars.ContextVar('event_bus_waiting_for_this', default=frozenset())


# ─── Event Bus ────────────────────────────────────────────────────────────────

class EventBus:
    """
    Pub/sub event bus with topic routing, persistence, replay,
    dead-letter, and request-reply.

    Usage:
        bus = event_bus(EventBusOptions(persistent=True))
        unsub = bus.subscribe('user.created', handler)
        bus.publish('user.created', {'id': 1, 'name': 'Alice'})
        history = bus.history('user.created')
    """

    def __init__(self, options: Optional[EventBusOptions] = None):
        opts = options or EventBusOptions()
        self._persistent = opts.persistent
        self._max_retries = max(0, opts.max_retries)  # a handler is always tried once
        self._use_dead_letter = opts.dead_letter
        self._max_history = opts.max_history

        self._subscriptions: List[_Subscription] = []
        self._event_log: Deque[Event] = deque(maxlen=opts.max_history)
        self._dead_letter: List[Dict[str, Any]] = []
        self._emitter = Emitter()
        self._tasks: set = set()
        self._plain_tasks: set = set()

    def publish(self, topic: str, payload: Any = None) -> Event:
        """Publish an event to a topic."""
        event = Event(topic=topic, payload=payload)

        if self._persistent:
            self._event_log.append(event)

        self._emitter.emit('publish', event)

        for sub in self._takers(topic):
            self._deliver(sub, event)

        return event

    def _takers(self, topic: str) -> List[_Subscription]:
        """The subscriptions that get an event on this topic. A one-event subscription takes it and goes."""
        takers: List[_Subscription] = []
        stay: List[_Subscription] = []
        for sub in self._subscriptions:
            matches = self._matches(sub.topic_pattern, topic)
            if matches:
                takers.append(sub)
            if not (matches and sub.once):
                stay.append(sub)
        if len(stay) < len(self._subscriptions):
            self._subscriptions = stay
        return takers

    def _deliver(self, sub: _Subscription, event: Event, returned: Optional[Callable] = None) -> Optional[asyncio.Future]:
        """Hand one event to one subscription: tried up to max_retries + 1 times, then the dead
        letter. Until 29 Nov 2026 a plain (not async) handler was never tried again: its first
        failure went to the dead letter. `returned` is there for a request, and hears what the handler
        gives back. Gives the task it runs in, if any."""
        if sub.pending is not None and not self._loop_running():
            if not sub.pending.done():  # published from a thread, while the loop still has earlier events
                sub.pending.get_loop().call_soon_threadsafe(self._deliver, sub, event, returned)
                return None
            sub.pending = None  # the loop it ran in is over: until 25 Dec 2026 every later publish raised
        if inspect.iscoroutinefunction(sub.handler) or sub.pending is not None or self._loop_running():
            # Decision 6, 30 Nov 2026 (BUGS row 264): with an event loop running, a plain handler too
            # runs after publish has returned, as the spec says ("publish doesn't wait for
            # handlers"). With no loop there is nothing to run it later, so it runs here, below.
            return self._schedule(sub, event, returned, None, plain=not inspect.iscoroutinefunction(sub.handler))
        last: Optional[Exception] = None
        for _ in range(self._max_retries + 1):
            try:
                result = sub.handler(event)
            except Exception as e:
                last = e
                continue
            if inspect.isawaitable(result):
                # A plain function that gave back an awaitable: that try goes on as async.
                return self._schedule(sub, event, returned, result)
            self._delivered(sub, event, result, returned)
            return None
        self._handle_delivery_failure(sub, event, last)
        return None

    @staticmethod
    def _loop_running() -> bool:
        try:
            asyncio.get_running_loop()
            return True
        except RuntimeError:
            return False

    def _schedule(self, sub: _Subscription, event: Event, returned: Optional[Callable], first: Any,
                  plain: bool = False) -> asyncio.Future:
        # After this subscription's earlier events, so it gets them in the order published (until
        # 29 Nov 2026 each async delivery ran on its own, and a retry could pass a later event).
        # A request too comes after them, but nothing waits for a request: requests made at the same time
        # run side by side, and one whose handler never ends holds nobody back.
        before = None if returned is not None and sub.id in _waiting_for_this.get() else sub.pending
        task = asyncio.ensure_future(self._deliver_async(sub, event, before, returned, first))
        if returned is None:
            sub.pending = task
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        if plain:
            self._plain_tasks.add(task)
            task.add_done_callback(self._plain_tasks.discard)
        return task

    def _delivered(self, sub: _Subscription, event: Event, result: Any, returned: Optional[Callable]) -> None:
        if returned is not None:
            returned(sub, result)
        self._emitter.emit('deliver', {'event': event, 'subscription': sub.id})

    async def _deliver_async(self, sub: _Subscription, event: Event, before: Optional[asyncio.Future],
                             returned: Optional[Callable], first: Any) -> None:
        if before is not None and not before.done():
            await asyncio.wait([before])
        _waiting_for_this.set((_waiting_for_this.get() if returned is not None else frozenset()) | {sub.id})
        last: Optional[BaseException] = None
        for attempt in range(self._max_retries + 1):
            try:
                result = first if attempt == 0 and first is not None else sub.handler(event)
                if inspect.isawaitable(result):
                    result = await result
            except (Exception, asyncio.CancelledError) as e:
                # A handler may also raise CancelledError because something it waited for was cancelled.
                # Until 25 Dec 2026 that event was lost without a word, and so was every later event of
                # this subscription.
                if _being_cancelled(e):
                    raise
                last = e
                continue
            self._delivered(sub, event, result, returned)
            return
        self._handle_delivery_failure(sub, event, last)

    async def settle(self) -> None:
        """Wait until every plain (not async) handler has had the events published so far. An async
        operation of a brick that owns a bus ends with this, so that whoever awaited the operation
        finds its plain listeners already told, as they were when publish ran them itself (until
        30 Nov 2026). Async handlers are not waited for; use flush for those."""
        while self._plain_tasks:
            await asyncio.gather(*list(self._plain_tasks), return_exceptions=True)

    async def flush(self) -> None:
        """Wait until every async delivery started so far has ended (added 29 Nov 2026)."""
        while self._tasks:
            await asyncio.gather(*list(self._tasks), return_exceptions=True)

    def _handle_delivery_failure(self, sub: _Subscription, event: Event, error: Optional[BaseException]) -> None:
        if self._use_dead_letter:
            entry = {
                'event': event,
                'error': str(error),
                'subscription': sub.id,
                'topic_pattern': sub.topic_pattern,
            }
            self._dead_letter.append(entry)
            self._emitter.emit('dead-letter', entry)
        self._emitter.emit('error', {'event': event, 'error': error})

    def subscribe(self, topic: str, handler: Callable) -> Callable:
        """Subscribe to a topic. Returns unsubscribe function."""
        sub = _Subscription(topic_pattern=topic, handler=handler)
        self._subscriptions.append(sub)

        def unsubscribe():
            if sub in self._subscriptions:
                self._subscriptions.remove(sub)

        return unsubscribe

    def subscribe_once(self, topic: str, handler: Callable) -> Callable:
        """Subscribe to a topic for one event only."""
        sub = _Subscription(topic_pattern=topic, handler=handler, once=True)
        self._subscriptions.append(sub)

        def unsubscribe():
            if sub in self._subscriptions:
                self._subscriptions.remove(sub)

        return unsubscribe

    async def request(self, topic: str, payload: Any, timeout: float = 5.0) -> Any:
        """
        Request-reply pattern: publish and wait for a response.
        Timeout in seconds.
        """
        loop = asyncio.get_event_loop()
        fut: asyncio.Future = loop.create_future()
        # One way to answer in every language (decided 30 Nov 2026): publish the answer to the
        # request's reply topic, `bus.reply(event, answer)`. That answer always wins. Python's older
        # way still works when nobody replies: a handler's return value, when it is not None.
        # (6 Dec 2026: any return value became the answer at once, ahead of the handler that called
        # reply, so a logger subscribed to `**` whose lambda returned a number answered every
        # request. A return value is now kept aside until every matching handler has run and the
        # plain deliveries, the reply among them, have settled; it is used only if no reply came.
        # Among return values, that of a handler subscribed to exactly this topic comes first.)
        # The request is delivered as publish delivers: tried again, after the subscription's events
        # published before it. Until 25 Dec 2026 its handlers ran inside this call, one after another and once each: a
        # slow one held the caller past the timeout, one that never ended held it for ever.
        deadline = loop.time() + timeout
        reply_topic = f'__reply__.{uuid.uuid4()}'
        event = Event(topic=topic, payload=payload, reply_topic=reply_topic)

        def answered(reply: Event) -> None:
            if not fut.done():
                fut.set_result(reply.payload)
        stop_listening = self.subscribe_once(reply_topic, answered)

        if self._persistent:
            self._event_log.append(event)

        self._emitter.emit('publish', event)

        returned: List[Any] = []        # return values of handlers subscribed to exactly this topic
        returned_wild: List[Any] = []   # and of handlers subscribed to a pattern that matches it

        def gave_back(sub: _Subscription, result: Any) -> None:
            if result is not None:
                (returned if sub.topic_pattern == topic else returned_wild).append(result)

        try:
            me = asyncio.current_task()
            deliveries = [d for d in [self._deliver(sub, event, gave_back) for sub in self._takers(topic)] if d is not None]

            # Until they have ended, and the plain deliveries too: a reply is one of those.
            while not fut.done():
                waiting = [t for t in [*deliveries, *self._plain_tasks] if t is not me and not t.done()]
                left = deadline - loop.time()
                if not waiting or left <= 0:
                    break
                await asyncio.wait([fut, *waiting], timeout=left, return_when=asyncio.FIRST_COMPLETED)
            if not fut.done() and (returned or returned_wild):
                fut.set_result((returned or returned_wild)[0])
            return await asyncio.wait_for(fut, timeout=max(0.0, deadline - loop.time()))
        except asyncio.TimeoutError:
            raise TimeoutError(f'Request to {topic} timed out after {timeout}s')
        finally:
            stop_listening()

    def reply(self, request: Any, payload: Any = None) -> None:
        """Answer a request: publish the answer to its reply topic. `request` is the event a handler
        was given, or the reply topic itself."""
        topic = request.reply_topic if isinstance(request, Event) else request
        if not topic:
            raise ValueError('reply: this event is not a request')
        self.publish(topic, payload)

    def replay(self, topic: str, from_ts: Optional[float] = None, to_ts: Optional[float] = None) -> List[Event]:
        """Re-emit historical events to current subscribers."""
        replayed = []
        for event in list(self._event_log):  # a handler may publish
            if not self._matches(topic, event.topic):
                continue
            if from_ts is not None and event.timestamp < from_ts:
                continue
            if to_ts is not None and event.timestamp > to_ts:
                continue

            # Delivered as when published: tried again, then the dead letter (until 29 Nov 2026 a
            # failure was dropped without a word).
            # A one-event subscription takes one (until 25 Dec 2026 it got every replayed event).
            for sub in self._takers(event.topic):
                self._deliver(sub, event)
            replayed.append(event)

        return replayed

    def history(self, topic: Optional[str] = None, limit: Optional[int] = None) -> List[Event]:
        """Return stored events, optionally filtered by topic."""
        events = list(self._event_log)
        if topic:
            events = [e for e in events if self._matches(topic, e.topic)]
        if limit:
            events = events[-limit:]
        return events

    def topics(self) -> List[str]:
        """Return all topics that have been published to."""
        seen: Dict[str, bool] = {}
        result = []
        for event in self._event_log:
            if event.topic not in seen:
                seen[event.topic] = True
                result.append(event.topic)
        return result

    def get_dead_letter(self) -> List[Dict[str, Any]]:
        """Return dead-lettered events."""
        return list(self._dead_letter)

    def on(self, event: str, fn: Callable) -> Callable:
        return self._emitter.on(event, fn)

    def _matches(self, pattern: str, topic: str) -> bool:
        """Match a topic against a pattern, part by part between dots: `*` is exactly one part,
        `**` one part or more, a part a star stands for is never empty, any other text is literal;
        as TypeScript and Go now do. Until 29 Nov 2026 this was fnmatch: `user.*` also matched
        `user.a.b` and `user.`, and `?` and `[...]` were wildcards too."""
        return _match_parts(pattern.split('.'), topic.split('.'))


# ─── Factory ──────────────────────────────────────────────────────────────────

def settled(method: Callable) -> Callable:
    """For an async method of a brick that keeps its bus in `self._event_bus`: when the method ends,
    by returning or by raising, the bus's plain handlers have been told what it published."""
    async def wrapper(self, *args, **kwargs):
        try:
            return await method(self, *args, **kwargs)
        finally:
            await self._event_bus.settle()
    wrapper.__name__, wrapper.__doc__, wrapper.__wrapped__ = method.__name__, method.__doc__, method
    return wrapper


def event_bus(options: Optional[EventBusOptions] = None) -> EventBus:
    """Create an event bus."""
    return EventBus(options)


__all__ = [
    'event_bus',
    'EventBus',
    'EventBusOptions',
    'Event',
]
