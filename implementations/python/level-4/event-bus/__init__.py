"""
event-bus — Level 4 Primitive

Pub/sub event system with topics, persistence, replay, dead-letter,
and request-reply pattern. The "nervous system" organ.

Composes from L3: queue, store, worker
Composes from L2: emitter, result
"""

from __future__ import annotations

import asyncio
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

@dataclass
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
    if not ps:
        return not ts
    if not ts:
        return False
    p, x = ps[0], ts[0]
    if p == '**':
        return x != '' and (_match_parts(ps[1:], ts[1:]) or _match_parts(ps, ts[1:]))
    if p == '*':
        return x != '' and _match_parts(ps[1:], ts[1:])
    return p == x and _match_parts(ps[1:], ts[1:])


@dataclass
class _Subscription:
    topic_pattern: str
    handler: Callable
    once: bool = False
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    pending: Optional[Any] = None  # the last async delivery to this subscription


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
        self._max_retries = opts.max_retries
        self._use_dead_letter = opts.dead_letter
        self._max_history = opts.max_history

        self._subscriptions: List[_Subscription] = []
        self._event_log: Deque[Event] = deque(maxlen=opts.max_history)
        self._dead_letter: List[Dict[str, Any]] = []
        self._emitter = Emitter()
        self._reply_handlers: Dict[str, asyncio.Future] = {}
        self._tasks: set = set()
        self._plain_tasks: set = set()

    def publish(self, topic: str, payload: Any = None) -> Event:
        """Publish an event to a topic."""
        event = Event(topic=topic, payload=payload)

        if self._persistent:
            self._event_log.append(event)

        self._emitter.emit('publish', event)

        # Check for request-reply
        reply_fut = self._reply_handlers.pop(event.id, None)

        # Find matching subscribers
        to_remove: List[_Subscription] = []
        for sub in list(self._subscriptions):
            if self._matches(sub.topic_pattern, topic):
                self._deliver(sub, event, reply_fut)
                if sub.once:
                    to_remove.append(sub)

        for sub in to_remove:
            if sub in self._subscriptions:
                self._subscriptions.remove(sub)

        return event

    def _deliver(self, sub: _Subscription, event: Event, reply_fut: Optional[asyncio.Future] = None) -> None:
        """Hand one event to one subscription: tried up to max_retries + 1 times, then the dead
        letter. Until 29 Nov 2026 a plain (not async) handler was never tried again: its first
        failure went to the dead letter."""
        if inspect.iscoroutinefunction(sub.handler) or sub.pending is not None or self._loop_running():
            # Decision 6, 30 Nov 2026 (BUGS row 264): with an event loop running, a plain handler too
            # runs after publish has returned, as the spec says ("publish doesn't wait for
            # handlers"). With no loop there is nothing to run it later, so it runs here, below.
            self._schedule(sub, event, reply_fut, None, plain=not inspect.iscoroutinefunction(sub.handler))
            return
        last: Optional[Exception] = None
        for _ in range(self._max_retries + 1):
            try:
                result = sub.handler(event)
            except Exception as e:
                last = e
                continue
            if inspect.isawaitable(result):
                # A plain function that gave back an awaitable: that try goes on as async.
                self._schedule(sub, event, reply_fut, result)
                return
            self._delivered(sub, event, result, reply_fut)
            return
        self._handle_delivery_failure(sub, event, last)

    @staticmethod
    def _loop_running() -> bool:
        try:
            asyncio.get_running_loop()
            return True
        except RuntimeError:
            return False

    def _schedule(self, sub: _Subscription, event: Event, reply_fut: Optional[asyncio.Future], first: Any,
                  plain: bool = False) -> None:
        # After this subscription's earlier events, so it gets them in the order published (until
        # 29 Nov 2026 each async delivery ran on its own, and a retry could pass a later event).
        task = asyncio.ensure_future(self._deliver_async(sub, event, sub.pending, reply_fut, first))
        sub.pending = task
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        if plain:
            self._plain_tasks.add(task)
            task.add_done_callback(self._plain_tasks.discard)

    def _delivered(self, sub: _Subscription, event: Event, result: Any, reply_fut: Optional[asyncio.Future]) -> None:
        self._emitter.emit('deliver', {'event': event, 'subscription': sub.id})
        if reply_fut and not reply_fut.done():
            reply_fut.set_result(result)

    async def _deliver_async(self, sub: _Subscription, event: Event, before: Optional[asyncio.Future],
                             reply_fut: Optional[asyncio.Future], first: Any) -> None:
        if before is not None:
            try:
                await before
            except Exception:
                pass
        last: Optional[Exception] = None
        for attempt in range(self._max_retries + 1):
            try:
                result = first if attempt == 0 and first is not None else sub.handler(event)
                if inspect.isawaitable(result):
                    result = await result
            except Exception as e:
                last = e
                continue
            self._delivered(sub, event, result, reply_fut)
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

    def _handle_delivery_failure(self, sub: _Subscription, event: Event, error: Exception) -> None:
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
        # request's reply topic, `bus.reply(event, answer)`. Python's older way still works: a
        # handler's return value, when it is not None, is the answer.
        reply_topic = f'__reply__.{uuid.uuid4()}'
        event = Event(topic=topic, payload=payload, reply_topic=reply_topic)

        def answered(reply: Event) -> None:
            if not fut.done():
                fut.set_result(reply.payload)
        stop_listening = self.subscribe_once(reply_topic, answered)

        if self._persistent:
            self._event_log.append(event)

        self._reply_handlers[event.id] = fut
        self._emitter.emit('publish', event)

        # Deliver to subscribers
        for sub in list(self._subscriptions):
            if self._matches(sub.topic_pattern, topic):
                try:
                    result = sub.handler(event)
                    if asyncio.iscoroutine(result):
                        result = await result
                    if result is not None and not fut.done():
                        fut.set_result(result)
                    self._emitter.emit('deliver', {'event': event, 'subscription': sub.id})
                except Exception as e:
                    self._handle_delivery_failure(sub, event, e)

                if sub.once and sub in self._subscriptions:
                    self._subscriptions.remove(sub)

        try:
            return await asyncio.wait_for(fut, timeout=timeout)
        except asyncio.TimeoutError:
            self._reply_handlers.pop(event.id, None)
            raise TimeoutError(f'Request to {topic} timed out after {timeout}s')
        finally:
            self._reply_handlers.pop(event.id, None)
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
        for event in self._event_log:
            if not self._matches(topic, event.topic):
                continue
            if from_ts is not None and event.timestamp < from_ts:
                continue
            if to_ts is not None and event.timestamp > to_ts:
                continue

            # Delivered as when published: tried again, then the dead letter (until 29 Nov 2026 a
            # failure was dropped without a word).
            for sub in list(self._subscriptions):
                if self._matches(sub.topic_pattern, event.topic):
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
