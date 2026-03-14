"""
event-bus — Level 4 Primitive

Pub/sub event system with topics, persistence, replay, dead-letter,
and request-reply pattern. The "nervous system" organ.

Composes from L3: queue, store, worker
Composes from L2: emitter, result
"""

from __future__ import annotations

import asyncio
import fnmatch
import importlib.util
import os
import sys
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from typing import (
    Any, Callable, Deque, Dict, List, Optional, Set, TypeVar, Union,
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


@dataclass
class EventBusOptions:
    persistent: bool = False
    max_retries: int = 3
    dead_letter: bool = True
    max_history: int = 10000


# ─── Subscription ─────────────────────────────────────────────────────────────

@dataclass
class _Subscription:
    topic_pattern: str
    handler: Callable
    once: bool = False
    id: str = field(default_factory=lambda: str(uuid.uuid4()))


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
                try:
                    result = sub.handler(event)
                    if asyncio.iscoroutine(result):
                        # Schedule async handler
                        asyncio.ensure_future(self._run_async_handler(sub, event))
                    else:
                        self._emitter.emit('deliver', {'event': event, 'subscription': sub.id})
                        # Check if this is a reply
                        if reply_fut and not reply_fut.done():
                            reply_fut.set_result(result)
                except Exception as e:
                    self._handle_delivery_failure(sub, event, e)

                if sub.once:
                    to_remove.append(sub)

        for sub in to_remove:
            if sub in self._subscriptions:
                self._subscriptions.remove(sub)

        return event

    async def _run_async_handler(self, sub: _Subscription, event: Event) -> None:
        retries = 0
        while retries <= self._max_retries:
            try:
                result = sub.handler(event)
                if asyncio.iscoroutine(result):
                    await result
                self._emitter.emit('deliver', {'event': event, 'subscription': sub.id})
                return
            except Exception as e:
                retries += 1
                if retries > self._max_retries:
                    self._handle_delivery_failure(sub, event, e)
                    return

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
        event = Event(topic=topic, payload=payload)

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
                    if not fut.done():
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

            # Re-deliver to current subscribers
            for sub in list(self._subscriptions):
                if self._matches(sub.topic_pattern, event.topic):
                    try:
                        sub.handler(event)
                    except Exception:
                        pass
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
        """Match topic against pattern, supporting wildcards."""
        if pattern == topic:
            return True
        # Convert dot-wildcard pattern to fnmatch
        # 'user.*' matches 'user.created', 'user.deleted'
        return fnmatch.fnmatch(topic, pattern)


# ─── Factory ──────────────────────────────────────────────────────────────────

def event_bus(options: Optional[EventBusOptions] = None) -> EventBus:
    """Create an event bus."""
    return EventBus(options)


__all__ = [
    'event_bus',
    'EventBus',
    'EventBusOptions',
    'Event',
]
