"""
queue — Level 3 Primitive
Async message queue with consumers and dead-letter handling.

Idiomatic Python patterns:
  - async iteration: `async for msg in queue:`
  - asyncio.Queue patterns for natural async flow
  - Context manager support

Composes from L2:
  - emitter (Emitter) for events

Features: FIFO, retry with delay, dead-letter, multiple consumers
(round-robin), pause/resume, drain, maxSize.
"""

from __future__ import annotations

import asyncio
import importlib.util
import os
import sys
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine, Generic, List, Optional, TypeVar

# ─── Load L2 modules ──────────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    """Load a module from a file path, registering it in sys.modules."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod  # register BEFORE exec to handle self-referencing
    spec.loader.exec_module(mod)
    return mod


_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
_L2 = os.path.join(_ROOT, 'implementations', 'python', 'level-2')

_emitter_mod = _load_module('emitter', os.path.join(_L2, 'emitter', '__init__.py'))
Emitter = _emitter_mod.Emitter

# ─── Types ────────────────────────────────────────────────────────────────────

T = TypeVar('T')
MessageHandler = Callable[[Any], Any]  # can be sync or async


@dataclass
class QueueOptions:
    max_size: Optional[int] = None
    max_retries: int = 3
    retry_delay_ms: float = 1000.0


class _Entry:
    """Internal queue entry tracking retries."""
    __slots__ = ('message', 'attempts')

    def __init__(self, message: Any, attempts: int = 0) -> None:
        self.message = message
        self.attempts = attempts


# ─── Queue ────────────────────────────────────────────────────────────────────

class Queue:
    """
    Async FIFO message queue with consumer round-robin, retry, and dead-letter.

    Supports async iteration:
        async for msg in queue:
            process(msg)
    """

    def __init__(self, options: Optional[QueueOptions] = None):
        opts = options or QueueOptions()
        self._max_size = opts.max_size
        self._max_retries = opts.max_retries
        self._retry_delay_ms = opts.retry_delay_ms

        self._items: deque[_Entry] = deque()
        self._dead: List[Any] = []
        self._consumers: List[MessageHandler] = []
        self._consumer_index: int = 0

        self._paused: bool = False
        self._processing: bool = False
        self._closed: bool = False

        self._emitter = Emitter()
        self._drain_futures: List[asyncio.Future] = []

        # asyncio.Event to signal new messages for async iteration
        self._iter_event: asyncio.Event = asyncio.Event()
        # asyncio.Queue for async iteration support
        self._iter_queue: asyncio.Queue = asyncio.Queue()

    # ── Async iteration protocol ──────────────────────────────────────────

    def __aiter__(self):
        """Support `async for msg in queue:` syntax."""
        return self

    async def __anext__(self):
        """Yield the next message from the queue.

        Blocks until a message is available. Raises StopAsyncIteration
        when the queue is closed and empty.
        """
        while True:
            try:
                msg = self._iter_queue.get_nowait()
                if msg is _STOP_SENTINEL:
                    raise StopAsyncIteration
                return msg
            except asyncio.QueueEmpty:
                if self._closed and self._iter_queue.empty():
                    raise StopAsyncIteration
                # Wait for signal instead of busy-polling
                self._iter_event.clear()
                await self._iter_event.wait()

    # ── Public API ──────────────────────────────────────────────────────────

    def push(self, message: Any) -> None:
        """Push a message onto the queue."""
        if self._max_size is not None and len(self._items) >= self._max_size:
            raise OverflowError(f'Queue is full (max_size={self._max_size})')
        self._items.append(_Entry(message=message))
        self._emitter.emit('push', message)
        # Feed the async iterator
        try:
            self._iter_queue.put_nowait(message)
            self._iter_event.set()
        except Exception:
            pass
        self._schedule_process()

    def push_batch(self, messages: List[Any]) -> None:
        """Push multiple messages onto the queue."""
        for msg in messages:
            if self._max_size is not None and len(self._items) >= self._max_size:
                raise OverflowError(f'Queue is full (max_size={self._max_size})')
            self._items.append(_Entry(message=msg))
            self._emitter.emit('push', msg)
            try:
                self._iter_queue.put_nowait(msg)
            except Exception:
                pass
        self._iter_event.set()
        self._schedule_process()

    def consume(self, handler: MessageHandler) -> Callable:
        """
        Register a consumer. Returns an unsubscribe function.
        Multiple consumers are served round-robin.
        """
        self._consumers.append(handler)
        self._schedule_process()

        def unsubscribe():
            if handler in self._consumers:
                self._consumers.remove(handler)

        return unsubscribe

    def pause(self) -> None:
        """Pause consumption."""
        self._paused = True

    def resume(self) -> None:
        """Resume consumption."""
        self._paused = False
        self._schedule_process()

    def size(self) -> int:
        """Current number of pending messages."""
        return len(self._items)

    def dead_letter(self) -> List[Any]:
        """Return list of dead-lettered messages."""
        return list(self._dead)

    def peek(self) -> Optional[Any]:
        """Peek at the next message without consuming it."""
        if self._items:
            return self._items[0].message
        return None

    def clear(self) -> None:
        """Clear all pending messages."""
        self._items.clear()

    def close(self) -> None:
        """Close the queue, stopping async iteration."""
        self._closed = True
        try:
            self._iter_queue.put_nowait(_STOP_SENTINEL)
            self._iter_event.set()
        except Exception:
            pass

    async def drain(self) -> None:
        """Wait until the queue is empty."""
        if not self._items:
            return
        loop = asyncio.get_event_loop()
        future: asyncio.Future = loop.create_future()
        self._drain_futures.append(future)
        await future

    def on(self, event: str, handler: Callable) -> Callable:
        """Subscribe to queue events. Returns unsubscribe function."""
        return self._emitter.on(event, handler)

    # ── Dunder methods for Pythonic usage ──────────────────────────────────

    def __len__(self) -> int:
        """Support len(queue)."""
        return self.size()

    def __bool__(self) -> bool:
        """Support `if queue:` — truthy when non-empty."""
        return len(self._items) > 0

    # ── Internal ───────────────────────────────────────────────────────────

    def _schedule_process(self) -> None:
        """Schedule async processing on the event loop if available."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                loop.create_task(self._process())
            else:
                # Will be processed when loop runs
                pass
        except RuntimeError:
            pass

    def _notify_drain_if_empty(self) -> None:
        if not self._items:
            self._emitter.emit('drain', {'size': 0})
            for fut in self._drain_futures:
                if not fut.done():
                    fut.set_result(None)
            self._drain_futures.clear()

    async def _process(self) -> None:
        """Main processing loop."""
        if self._processing or self._paused:
            return
        if not self._items or not self._consumers:
            return

        self._processing = True
        try:
            while not self._paused and self._items and self._consumers:
                entry = self._items.popleft()
                handler = self._consumers[self._consumer_index % len(self._consumers)]
                self._consumer_index += 1

                try:
                    result = handler(entry.message)
                    if asyncio.iscoroutine(result):
                        await result
                    self._emitter.emit('consume', entry.message)
                except Exception:
                    entry.attempts += 1
                    if entry.attempts <= self._max_retries:
                        self._emitter.emit('retry', {
                            'message': entry.message,
                            'attempt': entry.attempts,
                        })
                        if self._retry_delay_ms > 0:
                            await asyncio.sleep(self._retry_delay_ms / 1000.0)
                        # Re-queue at the front for retry
                        self._items.appendleft(entry)
                    else:
                        self._dead.append(entry.message)
                        self._emitter.emit('dead-letter', entry.message)
        finally:
            self._processing = False
            self._notify_drain_if_empty()


# ─── Sentinel for stopping async iteration ─────────────────────────────────

_STOP_SENTINEL = object()

# ─── Public factory ───────────────────────────────────────────────────────────

def queue(options: Optional[QueueOptions] = None) -> Queue:
    """Create a new Queue instance."""
    return Queue(options)


__all__ = [
    'queue',
    'Queue',
    'QueueOptions',
]
