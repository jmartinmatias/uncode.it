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
import inspect
import os
import sys
import threading
from collections import deque
from dataclasses import dataclass
from typing import Any, Callable, List, Optional, TypeVar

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
    __slots__ = ('message', 'attempts', 'cleared')

    def __init__(self, message: Any, attempts: int = 0) -> None:
        self.message = message
        self.attempts = attempts
        self.cleared = False  # thrown away by clear(): `async for` skips it


def _being_cancelled(e: BaseException) -> bool:
    """True when this task itself is being cancelled (as the event loop ends), not something the
    handler waited for."""
    cancelling = getattr(asyncio.current_task(), 'cancelling', None)  # Python 3.11 on; before, no telling
    return isinstance(e, asyncio.CancelledError) and (cancelling is None or cancelling() > 0)


# ─── Queue ────────────────────────────────────────────────────────────────────

class Queue:
    """
    Async FIFO message queue with consumer round-robin, retry, and dead-letter.

    Supports async iteration:
        async for msg in queue:
            process(msg)

    Without a consumer the loop is the consumer: a message it is given is consumed, and is not
    tried again. Beside a consumer the loop gets a copy of what the consumer gets.
    """

    def __init__(self, options: Optional[QueueOptions] = None):
        opts = options or QueueOptions()
        self._max_size = opts.max_size
        self._max_retries = opts.max_retries
        self._retry_delay_ms = opts.retry_delay_ms

        self._items: deque[_Entry] = deque()
        # The loop the queue last ran on, and a lock for the size check and the append, so that
        # pushes from several threads cannot pass max_size together (added 29 Nov 2026).
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._push_lock = threading.Lock()
        self._dead: List[Any] = []
        self._consumers: List[MessageHandler] = []
        self._consumer_index: int = 0

        self._paused: bool = False
        self._processing: bool = False
        self._closed: bool = False
        # A message taken from the line and not finished yet: being handled, or waiting to be
        # tried again. The queue is not empty while there is one.
        self._busy: bool = False
        # Goes up on every clear(): a message taken before a clear is dropped when it comes back.
        self._epoch: int = 0
        # Entries are kept for `async for` only once someone has started iterating. Keeping
        # them from the start would hold every message ever pushed, for ever.
        self._iterating: bool = False

        self._emitter = Emitter()
        self._drain_futures: List[asyncio.Future] = []

        # asyncio.Event to signal new messages for async iteration
        self._iter_event: asyncio.Event = asyncio.Event()
        # asyncio.Queue for async iteration support
        self._iter_queue: asyncio.Queue = asyncio.Queue()

    # ── Async iteration protocol ──────────────────────────────────────────

    def __aiter__(self):
        """Support `async for msg in queue:` syntax: what waits in the line, then what is pushed."""
        with self._push_lock:
            if not self._iterating:
                self._iterating = True
                self._feed_iterator(self._items)
        return self

    async def __anext__(self):
        """Yield the next message from the queue.

        Blocks until a message is available. Raises StopAsyncIteration
        when the queue is closed and everything was read.
        """
        self.__aiter__()
        self._loop = asyncio.get_running_loop()  # so that a push from another thread wakes this
        while True:
            # Without a consumer the loop is the one that consumes, so pause() holds it back.
            held = self._paused and not self._consumers and not self._closed
            if not held and not self._iter_queue.empty():
                entry = self._iter_queue.get_nowait()
                if entry.cleared:
                    continue
                self._consumed_by_iterator(entry)
                return entry.message
            if self._closed:
                raise StopAsyncIteration
            # Wait for signal instead of busy-polling
            self._iter_event.clear()
            await self._iter_event.wait()

    def _feed_iterator(self, entries) -> None:
        """Keep these entries for `async for`, once there is one. Called with the lock held."""
        if self._iterating:
            for entry in entries:
                self._iter_queue.put_nowait(entry)

    def _consumed_by_iterator(self, entry: _Entry) -> None:
        """Take a message out of the line that `async for` was given, when nobody else consumes.
        Until 25 Dec 2026 it stayed there: a queue with a limit was full for ever after `max_size`
        messages, though all were read, and drain() never came back."""
        if self._consumers:
            return
        with self._push_lock:
            if entry not in self._items:
                return  # a consumer that has left since had it
            self._items.remove(entry)
        self._emitter.emit('consume', entry.message)
        self._notify_drain_if_empty()

    # ── Public API ──────────────────────────────────────────────────────────

    def push(self, message: Any) -> None:
        """Push a message onto the queue."""
        with self._push_lock:
            if self._max_size is not None and len(self._items) >= self._max_size:
                raise OverflowError(f'Queue is full (max_size={self._max_size})')
            entry = _Entry(message=message)
            self._items.append(entry)
            self._feed_iterator([entry])
        self._emitter.emit('push', message)
        self._schedule_process()

    def push_batch(self, messages: List[Any]) -> None:
        """Push multiple messages onto the queue."""
        # All or nothing: a batch that does not fit is refused whole, not cut off in the middle.
        with self._push_lock:
            if self._max_size is not None and len(self._items) + len(messages) > self._max_size:
                raise OverflowError(f'Queue is full (max_size={self._max_size})')
            entries = [_Entry(message=msg) for msg in messages]
            self._items.extend(entries)
            self._feed_iterator(entries)
        for msg in messages:
            self._emitter.emit('push', msg)
        self._schedule_process()

    def consume(self, handler: MessageHandler) -> Callable:
        """
        Register a consumer. Returns an unsubscribe function.
        Multiple consumers are served round-robin.
        """
        # Each subscription is its own entry, as in the emitter (level 2), so its unsubscribe removes it and no other, and a second call does nothing. Until 29 Nov 2026 it removed the first entry holding the same function: with one function subscribed twice, unsubscribing one twice removed both.
        entry = lambda *a, _f=handler, **kw: _f(*a, **kw)
        self._consumers.append(entry)
        self._schedule_process()

        def unsubscribe():
            if entry in self._consumers:
                self._consumers.remove(entry)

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
        """Clear all pending messages. A message that is out being handled, or waiting to be
        tried again, is dropped when it comes back."""
        for entry in self._items:
            entry.cleared = True
        self._items.clear()
        self._epoch += 1
        waiting = getattr(self, '_waiting', None)
        if waiting is not None and not waiting.done():
            waiting.set_result(None)
        self._notify_drain_if_empty()

    def close(self) -> None:
        """Close the queue: `async for` ends once it has read what is left."""
        self._closed = True
        self._schedule_process()

    async def drain(self) -> None:
        """Wait until the queue is empty: nothing waiting and nothing out. A message being
        handled, or waiting to be tried again, is not consumed yet."""
        if not self._items and not self._busy:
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
        """Schedule async processing on the event loop if available, and wake `async for`.

        From another thread (SPEC: "Thread-safe: concurrent push/consume"), the loop the queue
        last ran on is asked to schedule it, safely. Until 29 Nov 2026 a push from another thread
        found no loop and did nothing: a message pushed so to an idle queue was never consumed."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None
        if loop is not None:
            self._loop = loop
            self._iter_event.set()
            loop.create_task(self._process())
            return
        home = self._loop
        if home is not None and not home.is_closed():
            try:
                home.call_soon_threadsafe(self._schedule_process)
            except RuntimeError:
                pass  # the loop closed in between

    def _notify_drain_if_empty(self) -> None:
        if not self._items and not self._busy:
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
                taken = self._epoch
                self._busy = True
                failed = False
                try:
                    result = handler(entry.message)
                    # Any handler may hand back async work, declared async or not: wait for it.
                    if inspect.isawaitable(result):
                        await result
                except (Exception, asyncio.CancelledError) as e:
                    # A handler may raise CancelledError because something it waited for was cancelled: it has
                    # failed. Until 25 Dec 2026 the message was lost, and the rest of the line stood still.
                    if _being_cancelled(e):
                        if taken == self._epoch:
                            self._items.appendleft(entry)
                        raise
                    failed = True

                if taken != self._epoch:
                    # The queue was cleared while this message was out: not retried, not a dead letter.
                    pass
                elif not failed:
                    self._emitter.emit('consume', entry.message)
                else:
                    entry.attempts += 1
                    if entry.attempts <= self._max_retries:
                        self._emitter.emit('retry', {
                            'message': entry.message,
                            'attempt': entry.attempts,
                        })
                        if self._retry_delay_ms > 0:
                            # A wait that clear() can end early; an endless delay sets no timer.
                            loop = asyncio.get_event_loop()
                            waiting = loop.create_future()
                            timer = None
                            if self._retry_delay_ms != float('inf'):
                                timer = loop.call_later(
                                    self._retry_delay_ms / 1000.0,
                                    lambda f=waiting: f.done() or f.set_result(None),
                                )
                            self._waiting = waiting
                            try:
                                await waiting
                            finally:
                                self._waiting = None
                                if timer is not None:
                                    timer.cancel()
                        # Back to the front of the line, unless the queue was cleared meanwhile
                        if taken == self._epoch:
                            self._items.appendleft(entry)
                    else:
                        self._dead.append(entry.message)
                        self._emitter.emit('dead-letter', entry.message)
                self._busy = False
        finally:
            self._busy = False
            self._processing = False
            self._notify_drain_if_empty()


# ─── Public factory ───────────────────────────────────────────────────────────

def queue(options: Optional[QueueOptions] = None) -> Queue:
    """Create a new Queue instance."""
    return Queue(options)


__all__ = [
    'queue',
    'Queue',
    'QueueOptions',
]
