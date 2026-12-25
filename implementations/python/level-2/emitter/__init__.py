"""
emitter — Event Emission Patterns

Provides event emitter functionality for implementing observer patterns
and decoupled communication between components.

Error handling:
    When an event listener raises an exception during ``emit()``, the error
    is logged via the ``logging`` module at WARNING level and execution
    continues to the next listener.  The exception is **not** re-raised,
    so a single misbehaving listener cannot break other listeners or the
    emitter itself.

Thread safety:
    The emitter is designed for single-threaded use. If concurrent access
    is needed, wrap calls with an external lock.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)

# Async listeners that run now. The event loop itself keeps only a weak hold on a task.
_beside: set = set()


def _run_beside(event: str, out: Any) -> None:
    """What an async listener gave to ``emit``, which does not wait: it runs on the event loop, and
    its error is logged like any listener's. Until 25 Dec 2026 it never ran."""
    try:
        task = asyncio.ensure_future(out, loop=asyncio.get_running_loop())
    except RuntimeError:
        if inspect.iscoroutine(out):
            out.close()
        logger.warning("Async listener for '%s' did not run: no event loop is running", event)
        return
    _beside.add(task)

    def ended(task: Any) -> None:
        _beside.discard(task)
        if not task.cancelled() and task.exception() is not None:
            logger.warning("Error in event listener for '%s': %s", event, task.exception())

    task.add_done_callback(ended)

EventHandler = Callable[..., None]
UnsubscribeFn = Callable[[], None]

# ── Listener ID generation (no global mutable counter) ──────────────────

_listener_counter: int = 0


def _next_listener_id() -> int:
    global _listener_counter
    _listener_counter += 1
    return _listener_counter


@dataclass(slots=True)
class EventListener:
    """Represents a single event listener."""
    handler: EventHandler
    once: bool = False
    listener_id: int = field(default_factory=_next_listener_id)
    fired: bool = False


# ── Emitter ──────────────────────────────────────────────────────────────

_NO_DATA = object()


class Emitter:
    """Event emitter with persistent, one-time, and wildcard listeners.

    Example::

        evt = Emitter()
        unsub = evt.on('login', lambda user: print(user))
        evt.emit('login', 'alice')
        unsub()  # stop listening
    """

    __slots__ = ('_listeners', '_wildcard_listeners')

    def __init__(self) -> None:
        self._listeners: Dict[str, List[EventListener]] = defaultdict(list)
        self._wildcard_listeners: List[EventListener] = []

    # ── on / once ────────────────────────────────────────────────────────

    def on(self, event: str, handler: EventHandler) -> UnsubscribeFn:
        """Register a persistent listener. Returns an unsubscribe function."""
        listener = EventListener(handler=handler)
        self._listeners[event].append(listener)

        removed = False

        def unsubscribe() -> None:
            nonlocal removed
            if removed:
                return
            removed = True
            current = self._listeners.get(event)  # .get: looking must not create the event
            if current is None:
                return
            try:
                current.remove(listener)
            except ValueError:
                return
            if not current:
                del self._listeners[event]

        return unsubscribe

    def once(self, event: str, handler: EventHandler) -> UnsubscribeFn:
        """Register a one-time listener that auto-unsubscribes after first trigger."""
        listener = EventListener(handler=handler, once=True)
        self._listeners[event].append(listener)

        removed = False

        def unsubscribe() -> None:
            nonlocal removed
            if removed:
                return
            removed = True
            current = self._listeners.get(event)  # .get: looking must not create the event
            if current is None:
                return
            try:
                current.remove(listener)
            except ValueError:
                return
            if not current:
                del self._listeners[event]

        return unsubscribe

    # ── emit ─────────────────────────────────────────────────────────────

    def emit(self, event: str, data: Any = _NO_DATA) -> None:
        """Emit an event to all registered listeners.

        Args:
            event: Event name to emit.
            data: Optional data passed to each listener.
        """
        # Those subscribed when the emit started are the ones told, in order.
        wildcard_listeners = self._wildcard_listeners[:]
        for listener in self._listeners.get(event, [])[:]:
            if not self._take_turn(event, listener):
                continue
            try:
                out = listener.handler() if data is _NO_DATA else listener.handler(data)
                if inspect.isawaitable(out):
                    _run_beside(event, out)
            except Exception as exc:
                logger.warning("Error in event listener for '%s': %s", event, exc)

        # Wildcard listeners
        for listener in wildcard_listeners:
            if not self._take_turn(None, listener):
                continue
            try:
                out = listener.handler({'event': event, 'data': None if data is _NO_DATA else data})
                if inspect.isawaitable(out):
                    _run_beside(event, out)
            except Exception as exc:
                logger.warning("Error in wildcard listener: %s", exc)

    def _take_turn(self, event: Optional[str], listener: EventListener) -> bool:
        """Whether *listener* is to be called now. A one-time listener is unsubscribed
        before it is called, so an emit made from inside it cannot call it again."""
        if not listener.once:
            return True
        if listener.fired:
            return False
        listener.fired = True
        current = self._wildcard_listeners if event is None else self._listeners.get(event)
        if current is not None:
            try:
                current.remove(listener)
            except ValueError:
                pass
            if event is not None and not current:
                del self._listeners[event]
        return True

    # ── on_any ───────────────────────────────────────────────────────────

    def on_any(self, handler: Callable[[Dict[str, Any]], None]) -> UnsubscribeFn:
        """Register a wildcard listener that receives all events.

        The handler receives ``{'event': name, 'data': payload}``.
        """
        listener = EventListener(handler=handler)
        self._wildcard_listeners.append(listener)

        removed = False

        def unsubscribe() -> None:
            nonlocal removed
            if removed:
                return
            removed = True
            try:
                self._wildcard_listeners.remove(listener)
            except ValueError:
                pass

        return unsubscribe

    # ── off / remove / list ──────────────────────────────────────────────

    def off(self, event: str, handler: Optional[EventHandler] = None) -> None:
        """Remove listener(s) for *event*.

        If *handler* is ``None``, all listeners for the event are removed.
        """
        if event not in self._listeners:
            return

        if handler is None:
            del self._listeners[event]
        else:
            self._listeners[event] = [
                l for l in self._listeners[event] if l.handler != handler  # obj.method is a new object each time
            ]
            if not self._listeners[event]:
                del self._listeners[event]

    def list_events(self) -> List[str]:
        """Return the names of all events that have listeners."""
        return list(self._listeners.keys())

    def listener_count(self, event: str) -> int:
        """Return the number of listeners for *event*."""
        return len(self._listeners.get(event, []))

    def remove_all_listeners(self, event: Optional[str] = None) -> None:
        """Remove all listeners, or all listeners for a specific event."""
        if event is None:
            self._listeners.clear()
            self._wildcard_listeners.clear()
        elif event in self._listeners:
            del self._listeners[event]


# ── Module-level convenience functions ───────────────────────────────────

def emitter() -> Emitter:
    """Create a new event emitter instance."""
    return Emitter()


def on(emitter_instance: Emitter, event: str, handler: EventHandler) -> UnsubscribeFn:
    """Register a persistent listener on *emitter_instance*."""
    return emitter_instance.on(event, handler)


def emit(emitter_instance: Emitter, event: str, data: Any = _NO_DATA) -> None:
    """Emit an event on *emitter_instance*."""
    emitter_instance.emit(event, data)


def once(emitter_instance: Emitter, event: str, handler: EventHandler) -> UnsubscribeFn:
    """Register a one-time listener on *emitter_instance*."""
    return emitter_instance.once(event, handler)


# ── Typed emitter ────────────────────────────────────────────────────────

class TypedEmitter(Emitter):
    """Event emitter that enforces per-event data type contracts."""

    def __init__(self, event_types: Optional[Dict[str, type]] = None) -> None:
        super().__init__()
        self._event_types: Dict[str, type] = event_types or {}

    def emit(self, event: str, data: Any = _NO_DATA) -> None:
        """Emit with optional type checking. With no data the listeners are called with no argument, as
        ``Emitter`` calls them (until 25 Dec 2026: with None). Neither that nor a None is checked.

        Raises:
            TypeError: If *data* does not match the registered type for *event*.
        """
        if event in self._event_types and data is not _NO_DATA and data is not None:
            expected = self._event_types[event]
            if not isinstance(data, expected):
                raise TypeError(
                    f"Event '{event}' expects {expected.__name__}, "
                    f"got {type(data).__name__}"
                )
        super().emit(event, data)


# ── Async emitter ────────────────────────────────────────────────────────

class AsyncEmitter(Emitter):
    """Emitter that supports awaiting async event handlers via ``emit_async``."""

    async def emit_async(self, event: str, data: Any = _NO_DATA) -> None:
        """Emit an event and ``await`` any async handlers."""
        wildcard_listeners = self._wildcard_listeners[:]  # as they are when the emit starts
        for listener in self._listeners.get(event, [])[:]:
            if not self._take_turn(event, listener):
                continue
            try:
                out = listener.handler() if data is _NO_DATA else listener.handler(data)
                # Any handler may hand back async work, declared async or not: wait for it.
                if inspect.isawaitable(out):
                    await out
            except Exception as exc:
                logger.warning("Error in async event listener for '%s': %s", event, exc)

        for listener in wildcard_listeners:
            if not self._take_turn(None, listener):
                continue
            try:
                out = listener.handler({'event': event, 'data': None if data is _NO_DATA else data})
                if inspect.isawaitable(out):
                    await out
            except Exception as exc:
                logger.warning("Error in wildcard listener: %s", exc)


__all__ = [
    'Emitter', 'TypedEmitter', 'AsyncEmitter',
    'emitter', 'on', 'emit', 'once',
    'EventHandler', 'UnsubscribeFn',
]
