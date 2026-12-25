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
from collections import deque
import inspect
import sys
import os
import importlib.util
import time
from typing import Any, Callable, Deque, Dict, List, Literal, Optional, Set, Tuple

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


def _whole_limit(n: Any) -> int:
    """How many tasks may run at once: a whole number, at least 1. Zero, a negative number or
    not-a-number would mean no task ever runs and every submit waits for ever."""
    try:
        if n != n or n < 1:
            return 1
        if n == float('inf'):
            return sys.maxsize
        return int(n)
    except TypeError:
        return 1


def _being_cancelled(e: BaseException) -> bool:
    """True when this task itself is being cancelled (by kill, or as the loop ends), not something the
    work waited for."""
    cancelling = getattr(asyncio.current_task(), 'cancelling', None)  # Python 3.11 on; before, no telling
    return isinstance(e, asyncio.CancelledError) and (cancelling is None or cancelling() > 0)


# ─── Worker ────────────────────────────────────────────────────────────────────

class Worker:
    """
    Long-running async task processor.

    Features:
    - Configurable concurrency
    - Per-task retries
    - Per-task timeout
    - Graceful stop (finish current) and kill (immediate, for good)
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
        self._concurrency = _whole_limit(concurrency)
        self._retries = retries
        self._timeout_ms = timeout_ms
        self._on_progress = on_progress

        self._status: WorkerStatus = 'idle'
        self._emitter = Emitter()

        # Tasks waiting, in the order they were submitted, and the tasks running now.
        # A deque (29 Nov 2026): list.pop(0) moved every waiting task, so a backlog made each start slower.
        self._waiting: Deque[_QueueItem] = deque()
        self._running: Dict[int, Tuple[_QueueItem, Any]] = {}
        # Kill is for good: a killed worker does not start again.
        self._killed = False
        # Whoever is waiting on stop().
        self._stop_waiters: List[asyncio.Future] = []

        # Metrics. A sum, not a list of every duration there ever was (until 25 Dec 2026).
        self._completed = 0
        self._failed = 0
        self._total_ms = 0.0
        # Async progress callbacks that run now. The event loop itself keeps only a weak hold on a task.
        self._beside: Set[asyncio.Future] = set()

    # ── Event subscription ──────────────────────────────────────────────────

    def on(self, event: str, fn: Callable) -> Callable:
        """Register an event listener. Returns unsubscribe function."""
        return self._emitter.on(event, fn)

    def _safely(self, fn: Callable, *args: Any) -> None:
        """A listener or progress callback that fails must not lose the task or stop the worker. An
        async one runs beside the task, which does not wait for it. Until 25 Dec 2026 it never ran."""
        try:
            out = fn(*args)
            if inspect.isawaitable(out):
                beside = asyncio.ensure_future(out)
                self._beside.add(beside)
                beside.add_done_callback(self._beside.discard)
                beside.add_done_callback(lambda ended: ended.cancelled() or ended.exception())
        except Exception:
            pass

    @staticmethod
    def _answer(item: _QueueItem, result: Any) -> None:
        """A task is answered exactly once."""
        if not item.future.done():
            item.future.set_result(result)

    # ── Lifecycle ───────────────────────────────────────────────────────────

    def start(self) -> None:
        """Begin processing tasks from the queue. A killed worker does not start again."""
        if self._killed:
            return
        if self._status not in ('idle', 'stopped'):
            return
        self._status = 'running'
        self._safely(self._emitter.emit, 'worker:start')
        self._pump()

    def _pump(self) -> None:
        while self._status == 'running' and len(self._running) < self._concurrency and self._waiting:
            item = self._waiting.popleft()
            if item.future.done():
                continue
            runner = asyncio.ensure_future(self._run_task(item))
            self._running[id(item)] = (item, runner)

    def _check_done(self) -> None:
        if self._status == 'stopping' and not self._running:
            for item in self._waiting:
                self._answer(item, err(Exception('Worker stopped')))
            self._waiting.clear()
            self._status = 'stopped'
            self._safely(self._emitter.emit, 'worker:stop')
            self._release_stop_waiters()

    def _release_stop_waiters(self) -> None:
        waiters, self._stop_waiters = self._stop_waiters, []
        for fut in waiters:
            if not fut.done():
                fut.set_result(None)

    async def stop(self) -> None:
        """
        Graceful stop: finish the tasks that are running, turn away the ones that are waiting.
        Comes back when the worker is stopped. Stopping a worker that was never started turns
        away what was waiting and leaves it stopped.
        """
        if self._status == 'stopped':
            return
        if self._status in ('idle', 'running'):
            self._status = 'stopping'
        fut: asyncio.Future = asyncio.get_event_loop().create_future()
        self._stop_waiters.append(fut)
        self._check_done()
        await fut

    def kill(self) -> None:
        """Immediate stop, for good: the running tasks are cancelled and answered with an error,
        the waiting ones are turned away, and the worker does not start again."""
        was_stopped = self._status == 'stopped'
        self._killed = True
        self._status = 'stopped'

        for item in self._waiting:
            self._answer(item, err(Exception('Worker killed')))
        self._waiting.clear()

        running, self._running = self._running, {}
        for item, runner in running.values():
            self._answer(item, err(Exception('Worker killed')))
            runner.cancel()

        if not was_stopped:
            self._safely(self._emitter.emit, 'worker:stop')
        self._release_stop_waiters()

    async def submit(self, task: Any) -> Any:
        """
        Queue a task for processing. Returns a Result.
        If the worker is stopped, returns Err immediately.
        Works before start() — tasks queue and process when started.
        """
        if self._status == 'stopped':
            return err(Exception('Worker stopped'))

        fut: asyncio.Future = asyncio.get_event_loop().create_future()
        self._waiting.append(_QueueItem(task=task, future=fut))
        self._pump()
        return await fut

    # ── Running one task ────────────────────────────────────────────────────

    async def _run_one(self, task: Any) -> Any:
        """Execute the task function once, with optional timeout."""
        if inspect.iscoroutinefunction(self._task_fn):
            coro = self._task_fn(task)
        else:
            loop = asyncio.get_event_loop()

            async def in_thread() -> Any:
                value = await loop.run_in_executor(None, self._task_fn, task)
                # A plain function may hand back async work: it is waited for, not returned un-run.
                if inspect.isawaitable(value):
                    value = await value
                return value

            coro = in_thread()

        if self._timeout_ms is not None:
            timeout_s = self._timeout_ms / 1000.0
            # Whether the limit passed is read from the wait, never from the kind of error:
            # asyncio.TimeoutError is the builtin TimeoutError, which the task itself may raise
            # (a socket timeout). That error must come out as the task's own (level 1 timeout, S12).
            pending = asyncio.ensure_future(coro)
            try:
                done, _ = await asyncio.wait({pending}, timeout=timeout_s)
            except asyncio.CancelledError:
                pending.cancel()
                raise
            if not done:
                pending.cancel()
                raise WorkerTimeoutError(f'Task timed out after {self._timeout_ms}ms')
            return pending.result()
        else:
            return await coro

    async def _run_task(self, item: _QueueItem) -> None:
        """Run a task with retries, emit events, update metrics."""
        task = item.task

        self._safely(self._emitter.emit, 'task:start', {'task': task})
        if self._on_progress:
            self._safely(self._on_progress, task)

        start_time = time.monotonic()
        # At least one attempt, whatever the retries setting says.
        try:
            max_attempts = max(1, int(self._retries) + 1)
        except (TypeError, ValueError, OverflowError):
            max_attempts = 1
        succeeded = False
        value: Any = None
        last_exc: Optional[BaseException] = None

        for _attempt in range(max_attempts):
            # Killed by a listener of its own start, or while it was tried: it is not tried (again).
            if id(item) not in self._running:
                return
            try:
                value = await self._run_one(task)
                succeeded = True
                break
            except (Exception, asyncio.CancelledError) as e:
                # The task may also raise CancelledError because something it waited for was cancelled.
                # Until 25 Dec 2026 nobody was then answered, its place was lost, and stop never ended.
                if _being_cancelled(e):
                    raise
                last_exc = e

        # Killed while this task ran: kill answered it, and it counts for nothing.
        if id(item) not in self._running:
            return
        del self._running[id(item)]

        if succeeded:
            self._total_ms += (time.monotonic() - start_time) * 1000
            self._completed += 1
            self._safely(self._emitter.emit, 'task:complete', {'result': value, 'task': task})
            self._answer(item, ok(value))
        else:
            self._failed += 1
            self._safely(self._emitter.emit, 'task:error', {'error': last_exc, 'task': task})
            self._answer(item, err(last_exc))

        self._pump()
        self._check_done()

    # ── Status & Metrics ────────────────────────────────────────────────────

    def status(self) -> WorkerStatus:
        return self._status

    def metrics(self) -> Dict[str, Any]:
        """Return worker throughput and error metrics.

        Returns:
            Dict with ``completed``, ``failed``, ``pending``, and ``avgDuration`` keys.
        """
        avg_duration = self._total_ms / self._completed if self._completed else 0.0
        queue_size = len(self._waiting)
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
