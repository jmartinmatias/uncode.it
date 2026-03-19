"""
scheduler — Task Scheduling

Provides task scheduling for delayed and repeating execution, supporting
both synchronous and asynchronous tasks.

Timing:
    ``schedule()`` / ``schedule_repeating()`` rely on ``threading.Timer``
    for precise per-task timing.  ``CronScheduler`` polls every 100 ms,
    so jobs may fire up to 100 ms late.
"""

from __future__ import annotations

import asyncio
import inspect
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Awaitable, Callable, List, Optional, Union

logger = logging.getLogger(__name__)

# Type aliases
Task = Union[Callable[[], Any], Callable[[], Awaitable[Any]]]
UnsubscribeFn = Callable[[], None]


class SchedulerError(Exception):
    """Base exception for scheduler errors."""


class TaskCancelledException(SchedulerError):
    """Raised when a task is cancelled."""


# ── ScheduledTask ────────────────────────────────────────────────────────

class ScheduledTask:
    """A scheduled task that can be cancelled."""

    __slots__ = ('task', 'delay_ms', 'repeating', 'cancelled', '_timer', '_future')

    def __init__(self, task: Task, delay_ms: float, repeating: bool = False) -> None:
        self.task = task
        self.delay_ms = delay_ms
        self.repeating = repeating
        self.cancelled = False
        self._timer: Optional[threading.Timer] = None
        self._future: Optional[Any] = None

    def cancel(self) -> None:
        """Cancel the scheduled task."""
        self.cancelled = True
        if self._timer is not None:
            self._timer.cancel()
        if self._future is not None:
            self._future.cancel()


# ── Module-level functions ───────────────────────────────────────────────

def _execute_task(task: Task) -> None:
    """Run *task*, handling both sync and async callables."""
    if inspect.iscoroutinefunction(task):
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(task())
        except RuntimeError:
            asyncio.run(task())
    else:
        task()


def schedule(task: Task, delay_ms: float) -> ScheduledTask:
    """Schedule *task* to run after *delay_ms* milliseconds.

    Args:
        task: Function to execute (sync or async).
        delay_ms: Delay in milliseconds.

    Returns:
        ``ScheduledTask`` that can be cancelled via ``.cancel()``.
    """
    if delay_ms < 0:
        raise ValueError("delay_ms must be >= 0")

    st = ScheduledTask(task, delay_ms)

    def _run() -> None:
        if st.cancelled:
            return
        try:
            _execute_task(task)
        except Exception as exc:
            logger.warning("Error in scheduled task: %s", exc)

    timer = threading.Timer(delay_ms / 1000.0, _run)
    timer.daemon = True
    st._timer = timer
    timer.start()
    return st


def schedule_repeating(task: Task, interval_ms: float) -> UnsubscribeFn:
    """Schedule *task* to run every *interval_ms* milliseconds.

    Args:
        task: Function to execute repeatedly.
        interval_ms: Interval in milliseconds.

    Returns:
        An unsubscribe function that stops the repeating task.
    """
    if interval_ms <= 0:
        raise ValueError("interval_ms must be > 0")

    cancelled = False

    def _run() -> None:
        nonlocal cancelled
        if cancelled:
            return
        try:
            _execute_task(task)
        except Exception as exc:
            logger.warning("Error in repeating task: %s", exc)
        if not cancelled:
            t = threading.Timer(interval_ms / 1000.0, _run)
            t.daemon = True
            t.start()

    initial = threading.Timer(interval_ms / 1000.0, _run)
    initial.daemon = True
    initial.start()

    def unsubscribe() -> None:
        nonlocal cancelled
        cancelled = True

    return unsubscribe


def delay(ms: float) -> None:
    """Block for *ms* milliseconds (synchronous)."""
    time.sleep(ms / 1000.0)


async def async_delay(ms: float) -> None:
    """Sleep for *ms* milliseconds (asynchronous)."""
    await asyncio.sleep(ms / 1000.0)


# ── Scheduler class ──────────────────────────────────────────────────────

class Scheduler:
    """Advanced scheduler with task-ID tracking and cancellation."""

    def __init__(self) -> None:
        self._tasks: dict[str, ScheduledTask] = {}
        self._next_id = 1
        self._executor = ThreadPoolExecutor(max_workers=4)

    def _make_id(self, task_id: Optional[str]) -> str:
        if task_id is None:
            tid = str(self._next_id)
            self._next_id += 1
            return tid
        return task_id

    def schedule(self, task: Task, delay_ms: float, task_id: Optional[str] = None) -> str:
        """Schedule a one-shot task with optional ID."""
        tid = self._make_id(task_id)
        st = ScheduledTask(task, delay_ms)
        self._tasks[tid] = st

        def _run() -> None:
            if tid not in self._tasks or self._tasks[tid].cancelled:
                return
            try:
                if inspect.iscoroutinefunction(task):
                    self._executor.submit(asyncio.run, task())
                else:
                    task()
            except Exception as exc:
                logger.warning("Error in scheduled task %s: %s", tid, exc)
            finally:
                self._tasks.pop(tid, None)

        timer = threading.Timer(delay_ms / 1000.0, _run)
        timer.daemon = True
        st._timer = timer
        timer.start()
        return tid

    def schedule_repeating(self, task: Task, interval_ms: float, task_id: Optional[str] = None) -> str:
        """Schedule a repeating task with optional ID."""
        tid = self._make_id(task_id)
        st = ScheduledTask(task, interval_ms, repeating=True)
        self._tasks[tid] = st

        def _run() -> None:
            if tid not in self._tasks or self._tasks[tid].cancelled:
                return
            try:
                if inspect.iscoroutinefunction(task):
                    self._executor.submit(asyncio.run, task())
                else:
                    task()
            except Exception as exc:
                logger.warning("Error in repeating task %s: %s", tid, exc)
            if tid in self._tasks and not self._tasks[tid].cancelled:
                t = threading.Timer(interval_ms / 1000.0, _run)
                t.daemon = True
                st._timer = t
                t.start()

        initial = threading.Timer(interval_ms / 1000.0, _run)
        initial.daemon = True
        st._timer = initial
        initial.start()
        return tid

    def cancel(self, task_id: str) -> bool:
        """Cancel a scheduled task by ID."""
        st = self._tasks.pop(task_id, None)
        if st is not None:
            st.cancel()
            return True
        return False

    def cancel_all(self) -> None:
        """Cancel all scheduled tasks."""
        for st in self._tasks.values():
            st.cancel()
        self._tasks.clear()

    def get_active_tasks(self) -> List[str]:
        """Return list of active task IDs."""
        return list(self._tasks)

    def shutdown(self) -> None:
        """Cancel all tasks and shut down the executor."""
        self.cancel_all()
        self._executor.shutdown(wait=True)


# ── Global scheduler ─────────────────────────────────────────────────────

_global_scheduler = Scheduler()


def schedule_with_id(task: Task, delay_ms: float, task_id: Optional[str] = None) -> str:
    """Schedule a task using the global scheduler with ID tracking."""
    return _global_scheduler.schedule(task, delay_ms, task_id)


def schedule_repeating_with_id(task: Task, interval_ms: float, task_id: Optional[str] = None) -> str:
    """Schedule a repeating task using the global scheduler."""
    return _global_scheduler.schedule_repeating(task, interval_ms, task_id)


def cancel_task(task_id: str) -> bool:
    """Cancel a task in the global scheduler."""
    return _global_scheduler.cancel(task_id)


def cancel_all_tasks() -> None:
    """Cancel all tasks in the global scheduler."""
    _global_scheduler.cancel_all()


def get_active_task_ids() -> List[str]:
    """Return active task IDs from the global scheduler."""
    return _global_scheduler.get_active_tasks()


# ── CronScheduler ────────────────────────────────────────────────────────

class CronScheduler:
    """Simple cron-like scheduler for recurring jobs at fixed intervals."""

    def __init__(self) -> None:
        self._jobs: dict[str, dict] = {}
        self._running = False
        self._thread: Optional[threading.Thread] = None

    def add_job(self, func: Callable, interval_seconds: int, job_id: Optional[str] = None) -> str:
        """Add a recurring job.

        Args:
            func: Function to execute.
            interval_seconds: Interval between executions.
            job_id: Optional identifier (auto-generated if omitted).

        Returns:
            The job ID.
        """
        if job_id is None:
            job_id = f"job_{len(self._jobs) + 1}"
        self._jobs[job_id] = {
            'func': func,
            'interval': interval_seconds,
            'last_run': 0.0,
            'active': True,
        }
        return job_id

    def remove_job(self, job_id: str) -> bool:
        """Remove a job. Returns ``True`` if it existed."""
        return self._jobs.pop(job_id, None) is not None

    def start(self) -> None:
        """Start the scheduler loop in a daemon thread."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the scheduler loop."""
        self._running = False
        if self._thread is not None:
            self._thread.join(timeout=1.0)
            self._thread = None

    def _loop(self) -> None:
        while self._running:
            now = time.time()
            for jid, info in list(self._jobs.items()):
                if not info['active']:
                    continue
                if now - info['last_run'] >= info['interval']:
                    try:
                        info['func']()
                        info['last_run'] = now
                    except Exception as exc:
                        logger.warning("Error in cron job %s: %s", jid, exc)
            time.sleep(0.1)


__all__ = [
    'schedule', 'schedule_repeating', 'delay', 'async_delay',
    'ScheduledTask', 'Scheduler', 'CronScheduler',
    'schedule_with_id', 'schedule_repeating_with_id', 'cancel_task', 'cancel_all_tasks',
    'get_active_task_ids',
    'SchedulerError', 'TaskCancelledException',
]
