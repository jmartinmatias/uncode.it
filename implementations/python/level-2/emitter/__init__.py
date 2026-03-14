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
"""

import logging
from typing import (
    Callable, TypeVar, Dict, List, Any, Optional, Set, Union
)
from collections import defaultdict
from dataclasses import dataclass, field
import threading

T = TypeVar('T')
EventHandler = Callable[[Any], None]
UnsubscribeFn = Callable[[], None]

logger = logging.getLogger(__name__)

# Thread-safe counter for listener IDs
_listener_counter = 0
_listener_counter_lock = threading.Lock()

def _next_listener_id() -> int:
    global _listener_counter
    with _listener_counter_lock:
        _listener_counter += 1
        return _listener_counter

@dataclass
class EventListener:
    """Represents a single event listener."""
    handler: EventHandler
    once: bool = False
    listener_id: int = field(default_factory=_next_listener_id)

class Emitter:
    """
    Event emitter that allows registering listeners and emitting events.

    Supports both persistent and one-time event listeners with automatic
    unsubscription functionality.
    """

    def __init__(self):
        self._listeners: Dict[str, List[EventListener]] = defaultdict(list)
        self._wildcard_listeners: List[EventListener] = []

    def on(self, event: str, handler: EventHandler) -> UnsubscribeFn:
        """
        Register a persistent event listener.

        Args:
            event: Event name to listen for
            handler: Function to call when event is emitted

        Returns:
            Function to unsubscribe the listener

        Example:
            >>> emitter = Emitter()
            >>> unsub = emitter.on('user:login', lambda user: print(f"User {user} logged in"))
            >>> emitter.emit('user:login', 'alice')
            >>> unsub()  # Remove listener
        """
        listener = EventListener(handler=handler, once=False)
        self._listeners[event].append(listener)

        def unsubscribe():
            if listener in self._listeners[event]:
                self._listeners[event].remove(listener)
                # Clean up empty event lists
                if not self._listeners[event]:
                    del self._listeners[event]

        return unsubscribe

    def once(self, event: str, handler: EventHandler) -> UnsubscribeFn:
        """
        Register a one-time event listener that automatically unsubscribes after first trigger.

        Args:
            event: Event name to listen for
            handler: Function to call when event is emitted

        Returns:
            Function to unsubscribe the listener (if not already triggered)

        Example:
            >>> emitter = Emitter()
            >>> emitter.once('ready', lambda: print("Ready!"))
            >>> emitter.emit('ready')  # Prints "Ready!" and auto-unsubscribes
        """
        listener = EventListener(handler=handler, once=True)
        self._listeners[event].append(listener)

        def unsubscribe():
            if listener in self._listeners[event]:
                self._listeners[event].remove(listener)
                if not self._listeners[event]:
                    del self._listeners[event]

        return unsubscribe

    _NO_DATA = object()

    def emit(self, event: str, data: Any = _NO_DATA) -> None:
        """
        Emit an event to all registered listeners.

        Args:
            event: Event name to emit
            data: Optional data to pass to listeners

        Example:
            >>> emitter = Emitter()
            >>> emitter.on('message', lambda msg: print(f"Received: {msg}"))
            >>> emitter.emit('message', 'Hello World')
        """
        # Copy listeners list to avoid modification during iteration
        listeners = self._listeners.get(event, []).copy()

        # Track listeners to remove (once listeners)
        to_remove = []

        for listener in listeners:
            # Mark once listeners for removal before calling handler
            # so they are removed even if the handler throws
            if listener.once:
                to_remove.append(listener)
            try:
                if data is not Emitter._NO_DATA:
                    listener.handler(data)
                else:
                    listener.handler()
            except Exception as e:
                logger.warning("Error in event listener for '%s': %s", event, e)

        # Remove once listeners
        for listener in to_remove:
            if listener in self._listeners[event]:
                self._listeners[event].remove(listener)

        # Clean up empty event lists
        if event in self._listeners and not self._listeners[event]:
            del self._listeners[event]

        # Emit to wildcard listeners
        for listener in self._wildcard_listeners.copy():
            try:
                listener.handler({'event': event, 'data': data})

                if listener.once:
                    self._wildcard_listeners.remove(listener)
            except Exception as e:
                logger.warning("Error in wildcard listener: %s", e)

    def on_any(self, handler: Callable[[Dict[str, Any]], None]) -> UnsubscribeFn:
        """
        Register a wildcard listener that receives all events.

        Args:
            handler: Function that receives {event: str, data: Any}

        Returns:
            Function to unsubscribe the listener

        Example:
            >>> emitter = Emitter()
            >>> unsub = emitter.on_any(lambda evt: print(f"Any event: {evt['event']}"))
        """
        listener = EventListener(handler=handler, once=False)
        self._wildcard_listeners.append(listener)

        def unsubscribe():
            if listener in self._wildcard_listeners:
                self._wildcard_listeners.remove(listener)

        return unsubscribe

    def off(self, event: str, handler: Optional[EventHandler] = None) -> None:
        """
        Remove event listener(s).

        Args:
            event: Event name
            handler: Specific handler to remove (if None, removes all for event)

        Example:
            >>> emitter = Emitter()
            >>> emitter.off('user:login')  # Remove all listeners
            >>> emitter.off('user:login', specific_handler)  # Remove specific listener
        """
        if event not in self._listeners:
            return

        if handler is None:
            # Remove all listeners for this event
            del self._listeners[event]
        else:
            # Remove specific handler
            self._listeners[event] = [
                listener for listener in self._listeners[event]
                if listener.handler != handler
            ]

            # Clean up empty list
            if not self._listeners[event]:
                del self._listeners[event]

    def list_events(self) -> List[str]:
        """
        Get list of all events that have listeners.

        Returns:
            List of event names

        Example:
            >>> emitter = Emitter()
            >>> emitter.on('event1', lambda: None)
            >>> emitter.list_events()
            ['event1']
        """
        return list(self._listeners.keys())

    def listener_count(self, event: str) -> int:
        """
        Get number of listeners for an event.

        Args:
            event: Event name

        Returns:
            Number of listeners

        Example:
            >>> emitter = Emitter()
            >>> emitter.listener_count('nonexistent')
            0
        """
        return len(self._listeners.get(event, []))

    def remove_all_listeners(self, event: Optional[str] = None) -> None:
        """
        Remove all listeners for an event, or all listeners entirely.

        Args:
            event: Specific event to clear, or None to clear all

        Example:
            >>> emitter = Emitter()
            >>> emitter.remove_all_listeners('user:login')  # Clear specific event
            >>> emitter.remove_all_listeners()  # Clear everything
        """
        if event is None:
            self._listeners.clear()
            self._wildcard_listeners.clear()
        else:
            if event in self._listeners:
                del self._listeners[event]

# Module-level convenience functions that match the spec API
def emitter() -> Emitter:
    """
    Create a new event emitter instance.

    Returns:
        New Emitter instance

    Example:
        >>> evt = emitter()
        >>> on(evt, 'test', lambda: print('test'))
    """
    return Emitter()

def on(emitter_instance: Emitter, event: str, handler: EventHandler) -> UnsubscribeFn:
    """
    Register persistent event listener on an emitter.

    Args:
        emitter_instance: Emitter to register on
        event: Event name
        handler: Event handler function

    Returns:
        Unsubscribe function

    Example:
        >>> evt = emitter()
        >>> unsub = on(evt, 'user:login', lambda user: print(user))
    """
    return emitter_instance.on(event, handler)

def emit(emitter_instance: Emitter, event: str, data: Any = Emitter._NO_DATA) -> None:
    """
    Emit event on an emitter.

    Args:
        emitter_instance: Emitter to emit on
        event: Event name
        data: Optional data to emit

    Example:
        >>> evt = emitter()
        >>> emit(evt, 'user:login', {'username': 'alice'})
    """
    emitter_instance.emit(event, data)

def once(emitter_instance: Emitter, event: str, handler: EventHandler) -> UnsubscribeFn:
    """
    Register one-time event listener on an emitter.

    Args:
        emitter_instance: Emitter to register on
        event: Event name
        handler: Event handler function

    Returns:
        Unsubscribe function

    Example:
        >>> evt = emitter()
        >>> once(evt, 'ready', lambda: print('Ready!'))
    """
    return emitter_instance.once(event, handler)

# Utility classes for specialized use cases
class TypedEmitter(Emitter):
    """
    Type-aware event emitter that enforces event-data type contracts.
    """

    def __init__(self, event_types: Optional[Dict[str, type]] = None):
        super().__init__()
        self._event_types = event_types or {}

    def emit(self, event: str, data: Any = None) -> None:
        """Emit with optional type checking."""
        if event in self._event_types and data is not None:
            expected_type = self._event_types[event]
            if not isinstance(data, expected_type):
                raise TypeError(f"Event '{event}' expects {expected_type}, got {type(data)}")

        super().emit(event, data)

class AsyncEmitter(Emitter):
    """
    Async-aware emitter that can handle async event handlers.
    Note: This is a simplified version - full async support would require asyncio integration.
    """

    async def emit_async(self, event: str, data: Any = None) -> None:
        """Emit event and await all async handlers."""
        import asyncio
        import inspect

        listeners = self._listeners.get(event, []).copy()
        to_remove = []

        for listener in listeners:
            try:
                if inspect.iscoroutinefunction(listener.handler):
                    if data is not None:
                        await listener.handler(data)
                    else:
                        await listener.handler()
                else:
                    # Regular handler
                    if data is not None:
                        listener.handler(data)
                    else:
                        listener.handler()

                if listener.once:
                    to_remove.append(listener)
            except Exception as e:
                logger.warning("Error in async event listener for '%s': %s", event, e)

        # Remove once listeners
        for listener in to_remove:
            if listener in self._listeners[event]:
                self._listeners[event].remove(listener)

        # Clean up empty event lists
        if event in self._listeners and not self._listeners[event]:
            del self._listeners[event]

__all__ = [
    'Emitter', 'TypedEmitter', 'AsyncEmitter',
    'emitter', 'on', 'emit', 'once',
    'EventHandler', 'UnsubscribeFn'
]
