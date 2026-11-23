"""
worker — Level 3 Primitive

Long-running async task processor with lifecycle management.

Composes from:
  - result (Ok, Err) from level-2
  - emitter (Emitter) from level-2
  - circuit-breaker from level-2 (loaded via importlib for dashed directory)

Uses asyncio for concurrency.
"""

from __future__ import annotations

import asyncio
import inspect
import sys
import os
import importlib.util
import time
from typing import Any, Callable, Dict, List, Literal, Optional, Tuple

# ─── Load level-2 modules ──────────────────────────────────────────────────────

def _load_module(name: str, path: str):
    """Load a Python module from an absolute file path."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)  # type: ignore
    return mod

_here = os.path.dirname(os.path.abspath(__file__))
_l2 = os.path.normpath(os.path.join(_here, '..', '..', 'level-2'))

# Load result module
_result_mod = _load_module(
    'l3_worker_result',
    os.path.join(_l2, 'result', '__init__.py'),
)
Ok = _result_mod.Ok
Err = _result_mod.Err
ok = _result_mod.ok
err = _result_mod.err
Result = _result_mod.Result

# Load emitter module
_emitter_mod = _load_module(
    'l3_worker_emitter',
    os.path.join(_l2, 'emitter', '__init__.py'),
)
Emitter = _emitter_mod.Emitter

# Load circuit-breaker module (dashed directory name requires importlib)
_cb_mod = _load_module(
    'l3_worker_circuit_breaker',
    os.path.join(_l2, 'circuit-breaker', '__init__.py'),
)
CircuitBreaker = _cb_mod.CircuitBreaker
CircuitBreakerOptions = _cb_mod.CircuitBreakerOptions

# ─── Types ─────────────────────────────────────────────────────────────────────

WorkerStatus = Literal['idle', 'running', 'stopping', 'stopped']
WorkerEvent = Literal['task:start', 'task:complete', 'task:error', 'worker:start', 'worker:stop']


class WorkerTimeoutError(Exception):
    """Raised when a task exceeds its time limit."""
    pass


# ─── Internal queue item ───────────────────────────────────────────────────────

class _QueueItem:
    __slots__ = ('task', 'future')

    def __init__(self, task: Any, future: asyncio.Future):
        self.task = task
        self.future = future


# ─── Worker ────────────────────────────────────────────────────────────────────

class Worker:
    """
    Long-running async task processor.

    Features:
    - Configurable concurrency
    - Per-task retries
    - Per-task timeout
    - Graceful stop (finish current) and kill (immediate)
    - Event emission for lifecycle events
    - Metrics tracking
    """

    def __init__(
        self,
        task_fn: Callable[..., Any],
        *,
        concurrency: int = 1,
        retries: int = 0,
        timeout_ms: Optional[float] = None,
        on_progress: Optional[Callable] = None,
    ):
        self._task_fn = task_fn
        self._concurrency = concurrency
        self._retries = retries
        self._timeout_ms = timeout_ms
        self._on_progress = on_progress

        self._status: WorkerStatus = 'idle'
        self._emitter = Emitter()

        # Queue and workers created lazily on start()
        self._queue: Optional[asyncio.Queue] = None
        self._worker_tasks: List[asyncio.Task] = []

        # Track pending futures for kill/stop
        self._pending_futures: List[asyncio.Future] = []

        # Metrics
        self._completed = 0
        self._failed = 0
        self._durations: List[float] = []

    # ── Event subscription ──────────────────────────────────────────────────

    def on(self, event: str, fn: Callable) -> Callable:
        """Register an event listener. Returns unsubscribe function."""
        return self._emitter.on(event, fn)

    # ── Lifecycle ───────────────────────────────────────────────────────────

    def start(self) -> None:
        """Begin processing tasks from the queue."""
        if self._status not in ('idle', 'stopped'):
            return

        # Create queue if not already created (pre-start submits may have created one)
        if self._queue is None:
            self._queue = asyncio.Queue()

        self._status = 'running'
        self._worker_tasks = []

        for _ in range(self._concurrency):
            t = asyncio.ensure_future(self._worker_loop())
            self._worker_tasks.append(t)

        self._emitter.emit('worker:start')

    async def stop(self) -> None:
        """
        Graceful stop: finish currently-active tasks, reject queued (waiting) tasks.
        """
        if self._status == 'stopped':
            return
        if self._status != 'running':
            return

        self._status = 'stopping'

        if self._queue is not None:
            # First: drain and reject all items currently waiting in the queue
            # (not yet picked up by workers).  Active tasks will finish naturally.
            drained: List[_QueueItem] = []
            while not self._queue.empty():
                try:
                    item = self._queue.get_nowait()
                    if item is not None:
                        drained.append(item)
                    self._queue.task_done()
                except asyncio.QueueEmpty:
                    break

            for item in drained:
                if not item.future.done():
                    item.future.set_result(err(Exception('Worker stopped')))

            # Then: send sentinels so the worker loops exit after finishing active tasks
            for _ in range(self._concurrency):
                await self._queue.put(None)

            # Wait for worker loops to drain
            if self._worker_tasks:
                await asyncio.gather(*self._worker_tasks, return_exceptions=True)

        # Reject any pending futures that haven't been resolved
        for fut in list(self._pending_futures):
            if not fut.done():
                fut.set_result(err(Exception('Worker stopped')))
        self._pending_futures.clear()

        self._status = 'stopped'
        self._queue = None
        self._emitter.emit('worker:stop')

    def kill(self) -> None:
        """Immediate stop: cancel worker tasks, reject all pending."""
        prev_status = self._status
        self._status = 'stopped'

        # Cancel all worker coroutines
        for t in self._worker_tasks:
            t.cancel()
        self._worker_tasks.clear()

        # Drain queue
        if self._queue is not None:
            while not self._queue.empty():
                try:
                    item = self._queue.get_nowait()
                    if item is not None and not item.future.done():
                        item.future.set_result(err(Exception('Worker killed')))
                except asyncio.QueueEmpty:
                    break

        # Reject all pending futures
        for fut in list(self._pending_futures):
            if not fut.done():
                fut.set_result(err(Exception('Worker killed')))
        self._pending_futures.clear()

        if prev_status != 'stopped':
            self._emitter.emit('worker:stop')

    async def submit(self, task: Any) -> Any:
        """
        Queue a task for processing. Returns a Result.
        If the worker is stopped, returns Err immediately.
        Works before start() — tasks queue and process when started.
        """
        if self._status == 'stopped':
            return err(Exception('Worker stopped'))

        loop = asyncio.get_event_loop()
        fut: asyncio.Future = loop.create_future()
        self._pending_futures.append(fut)

        item = _QueueItem(task=task, future=fut)

        if self._queue is None:
            # Not yet started — create a temporary queue to hold pre-start tasks
            self._queue = asyncio.Queue()

        await self._queue.put(item)

        try:
            result = await fut
        finally:
            # Remove from pending list
            try:
                self._pending_futures.remove(fut)
            except ValueError:
                pass

        return result

    # ── Internal worker loop ────────────────────────────────────────────────

    async def _worker_loop(self) -> None:
        """Process items from the queue until sentinel (None) received."""
        while True:
            item = await self._queue.get()

            if item is None:
                # Sentinel — time to stop
                self._queue.task_done()
                break

            if item.future.done():
                # Already cancelled/rejected
                self._queue.task_done()
                continue

            try:
                await self._run_task(item)
            finally:
                self._queue.task_done()

    async def _run_one(self, task: Any) -> Any:
        """Execute the task function once, with optional timeout."""
        if inspect.iscoroutinefunction(self._task_fn):
            coro = self._task_fn(task)
        else:
            loop = asyncio.get_event_loop()
            coro = loop.run_in_executor(None, self._task_fn, task)

        if self._timeout_ms is not None:
            timeout_s = self._timeout_ms / 1000.0
            # Whether the limit passed is read from the wait, never from the kind of error:
            # asyncio.TimeoutError is the builtin TimeoutError, which the task itself may raise
            # (a socket timeout). That error must come out as the task's own (level 1 timeout, S12).
            pending = asyncio.ensure_future(coro)
            done, _ = await asyncio.wait({pending}, timeout=timeout_s)
            if not done:
                pending.cancel()
                raise WorkerTimeoutError(f'Task timed out after {self._timeout_ms}ms')
            return pending.result()
        else:
            return await coro

    async def _run_task(self, item: _QueueItem) -> None:
        """Run a task with retries, emit events, update metrics."""
        task = item.task
        fut = item.future

        if fut.done():
            return

        self._emitter.emit('task:start', {'task': task})
        if self._on_progress:
            self._on_progress(task)

        start_time = time.monotonic()
        max_attempts = self._retries + 1
        last_exc: Optional[Exception] = None

        for attempt in range(max_attempts):
            try:
                result_value = await self._run_one(task)
                duration = (time.monotonic() - start_time) * 1000
                self._durations.append(duration)
                self._completed += 1
                self._emitter.emit('task:complete', {'result': result_value, 'task': task})
                if not fut.done():
                    fut.set_result(ok(result_value))
                return
            except Exception as e:
                last_exc = e
                # If more retries remain, continue
                if attempt < max_attempts - 1:
                    continue

        # All attempts exhausted
        self._failed += 1
        self._emitter.emit('task:error', {'error': last_exc, 'task': task})
        if not fut.done():
            fut.set_result(err(last_exc))

    # ── Status & Metrics ────────────────────────────────────────────────────

    def status(self) -> WorkerStatus:
        return self._status

    def metrics(self) -> Dict[str, Any]:
        """Return worker throughput and error metrics.

        Returns:
            Dict with ``completed``, ``failed``, ``pending``, and ``avgDuration`` keys.
        """
        n = len(self._durations)
        avg_duration = sum(self._durations) / n if n else 0.0
        queue_size = self._queue.qsize() if self._queue is not None else 0
        return {
            'completed': self._completed,
            'failed': self._failed,
            'pending': queue_size,
            'avgDuration': avg_duration,
        }


# ─── Factory function ──────────────────────────────────────────────────────────

def worker(
    task_fn: Callable,
    *,
    concurrency: int = 1,
    retries: int = 0,
    timeout_ms: Optional[float] = None,
    on_progress: Optional[Callable] = None,
) -> Worker:
    """
    Create a Worker for processing async tasks.

    Args:
        task_fn: Async function that processes each task.
        concurrency: Number of tasks processed simultaneously (default 1).
        retries: Number of retry attempts on failure (default 0).
        timeout_ms: Per-task timeout in milliseconds (default None).
        on_progress: Optional callback called when a task starts.

    Returns:
        A Worker instance.

    Example:
        >>> async def process(item):
        ...     return item * 2
        >>> w = worker(process, concurrency=2)
        >>> w.start()
        >>> result = await w.submit(5)
        >>> result  # Ok(10)
    """
    return Worker(
        task_fn,
        concurrency=concurrency,
        retries=retries,
        timeout_ms=timeout_ms,
        on_progress=on_progress,
    )


__all__ = [
    'Worker',
    'worker',
    'WorkerStatus',
    'WorkerEvent',
    'WorkerTimeoutError',
    'Ok',
    'Err',
    'ok',
    'err',
]
