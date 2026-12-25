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

class _Stopper:
    """Gives a repeating plan's unsubscribe the `cancel()` of a timer."""
    __slots__ = ('cancel',)

    def __init__(self, stop: Callable[[], None]) -> None:
        self.cancel = stop


class ScheduledTask:
    """A scheduled task that can be cancelled, and whose result can be read.

    ``result(timeout)`` waits for the task and gives back what it returned. It raises the
    task's own error if the task failed, and ``TaskCancelledException`` if the task was
    cancelled before it started. Until 24 Nov 2026 there was no way to read the result:
    a failure was only written to the log.
    """

    __slots__ = ('task', 'delay_ms', 'repeating', 'cancelled', '_timer', '_future',
                 '_done', '_value', '_error', '_started', '_lock')

    def __init__(self, task: Task, delay_ms: float, repeating: bool = False) -> None:
        self.task = task
        self.delay_ms = delay_ms
        self.repeating = repeating
        self.cancelled = False
        self._timer: Optional[threading.Timer] = None
        self._future: Optional[Any] = None
        self._done = threading.Event()
        self._value: Any = None
        self._error: Optional[BaseException] = None
        self._started = False
        self._lock = threading.Lock()

    def cancel(self) -> None:
        """Cancel the scheduled task. Once the task has started, this changes nothing."""
        with self._lock:
            if self._started:
                return
            self.cancelled = True
        if self._timer is not None:
            self._timer.cancel()
        if self._future is not None:
            self._future.cancel()
        self._done.set()

    def done(self) -> bool:
        """Whether the task has finished or was cancelled."""
        return self._done.is_set()

    def result(self, timeout: Optional[float] = None) -> Any:
        """Wait for the task and return its result, or raise why there is none."""
        if not self._done.wait(timeout):
            raise TimeoutError("the scheduled task has not finished")
        if self.cancelled:
            raise TaskCancelledException("the scheduled task was cancelled")
        if self._error is not None:
            raise self._error
        return self._value


# ── Module-level functions ───────────────────────────────────────────────

def _execute_task(task: Task) -> Any:
    """Run *task* and give back its result. Work it hands back to wait for is run too.

    Until 24 Nov 2026 only a function declared ``async`` was recognised: a plain function
    that handed back a coroutine had it thrown away, never run.
    """
    outcome = task()
    if not inspect.isawaitable(outcome):
        return outcome
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        async def _wait() -> Any:
            return await outcome
        return asyncio.run(_wait())
    return loop.create_task(outcome) if inspect.iscoroutine(outcome) else asyncio.ensure_future(outcome)


def schedule(task: Task, delay_ms: float) -> ScheduledTask:
    """Schedule *task* to run after *delay_ms* milliseconds.

    Args:
        task: Function to execute (sync or async).
        delay_ms: Delay in milliseconds.

    Returns:
        ``ScheduledTask``: cancel it with ``.cancel()``, read it with ``.result()``.
    """
    if delay_ms < 0:
        raise ValueError("delay_ms must be >= 0")

    st = ScheduledTask(task, delay_ms)

    def _run() -> None:
        with st._lock:
            if st.cancelled:
                return
            st._started = True
        try:
            st._value = _execute_task(task)
        except BaseException as exc:  # asyncio.CancelledError is no Exception: it was lost until 25 Dec 2026
            st._error = exc
            logger.warning("Error in scheduled task: %s", exc)
        finally:
            st._done.set()

    timer = threading.Timer(delay_ms / 1000.0, _run)
    timer.daemon = True
    st._timer = timer
    timer.start()
    return st


def schedule_repeating(task: Task, interval_ms: float) -> UnsubscribeFn:
    """Schedule *task* to run every *interval_ms* milliseconds.

    Runs are planned at start + k * interval, so the time a run takes does not push the
    later ones back. Until 24 Nov 2026 the next run was timed from the end of the last one:
    a 30 ms task on a 40 ms interval ran every 70 ms. A run that is still going when the
    next is due makes that next one late; runs it missed altogether are skipped.

    Args:
        task: Function to execute repeatedly.
        interval_ms: Interval in milliseconds.

    Returns:
        An unsubscribe function that stops the repeating task.
    """
    if interval_ms <= 0:
        raise ValueError("interval_ms must be > 0")

    interval = interval_ms / 1000.0
    start = time.monotonic()
    state = {"cancelled": False, "k": 0, "timer": None}

    def _plan() -> None:
        now = time.monotonic()
        state["k"] = max(state["k"] + 1, int((now - start) / interval) + 1)
        t = threading.Timer(max(0.0, start + state["k"] * interval - now), _run)
        t.daemon = True
        state["timer"] = t
        t.start()

    def _run() -> None:
        if state["cancelled"]:
            return
        try:
            _execute_task(task)
        except BaseException as exc:  # until 25 Dec 2026 an asyncio.CancelledError ended the repeating
            logger.warning("Error in repeating task: %s", exc)
        if not state["cancelled"]:
            _plan()

    _plan()

    def unsubscribe() -> None:
        state["cancelled"] = True
        if state["timer"] is not None:
            state["timer"].cancel()

    return unsubscribe


def delay(ms: float) -> None:
    """Block for *ms* milliseconds (synchronous)."""
    time.sleep(ms / 1000.0)


async def async_delay(ms: float) -> None:
    """Sleep for *ms* milliseconds (asynchronous)."""
    await asyncio.sleep(ms / 1000.0)


# ── Scheduler class ──────────────────────────────────────────────────────

class Scheduler:
    """Advanced scheduler with task-ID tracking and cancellation.

    An ID names one task. A task given an ID that is in use takes the place of the one that had
    it, which is cancelled. Until 25 Dec 2026 the first of the two removed the ID when it had
    run, and the second then never ran, without a word.
    """

    def __init__(self) -> None:
        self._tasks: dict[str, ScheduledTask] = {}
        self._next_id = 1
        self._lock = threading.RLock()
        self._executor = ThreadPoolExecutor(max_workers=4)

    def _make_id(self, task_id: Optional[str]) -> str:
        if task_id is not None:
            return task_id
        while str(self._next_id) in self._tasks:
            self._next_id += 1
        self._next_id += 1
        return str(self._next_id - 1)

    def _name(self, tid: str, st: ScheduledTask) -> None:
        before = self._tasks.get(tid)
        if before is not None:
            before.cancel()
        self._tasks[tid] = st

    def schedule(self, task: Task, delay_ms: float, task_id: Optional[str] = None) -> str:
        """Schedule a one-shot task with optional ID, by the rules of the function `schedule`."""
        def _run() -> Any:
            try:
                outcome = task()
                if not inspect.isawaitable(outcome):
                    return outcome
                return self._executor.submit(_execute_task, lambda: outcome).result()
            finally:
                with self._lock:
                    if self._tasks.get(tid) is st:
                        del self._tasks[tid]

        with self._lock:  # _run may be over before schedule() is back: it waits for the ID
            tid = self._make_id(task_id)
            st = schedule(_run, max(0.0, delay_ms))
            self._name(tid, st)
        return tid

    def schedule_repeating(self, task: Task, interval_ms: float, task_id: Optional[str] = None) -> str:
        """Schedule a repeating task with optional ID, on the same plan as `schedule_repeating`:
        runs at start + k * interval, so the time a run takes does not push the later ones back.
        Until 29 Nov 2026 this method had a copy of its own, which timed each run from the end of
        the last one (the fault fixed in the function on 24 Nov 2026), and no test ran it."""
        if interval_ms <= 0:
            raise ValueError("interval_ms must be > 0")
        st = ScheduledTask(task, interval_ms, repeating=True)

        def _run() -> Any:
            return None if st.cancelled else task()

        with self._lock:
            tid = self._make_id(task_id)
            st._timer = _Stopper(schedule_repeating(_run, interval_ms))  # cancel() stops it
            self._name(tid, st)
        return tid

    def cancel(self, task_id: str) -> bool:
        """Cancel a scheduled task by ID. False if there is none, or if it has started: then the
        cancel changes nothing, and the task keeps its ID until it is done."""
        with self._lock:
            st = self._tasks.get(task_id)
            if st is None:
                return False
            st.cancel()
            if st.cancelled:
                del self._tasks[task_id]
            return st.cancelled

    def cancel_all(self) -> None:
        """Cancel all scheduled tasks."""
        with self._lock:
            for tid in list(self._tasks):
                self.cancel(tid)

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
    """Simple cron-like scheduler for recurring jobs at fixed intervals.

    A job runs at the start and then once per interval, whether it succeeds or fails.
    """

    def __init__(self) -> None:
        self._jobs: dict[str, dict] = {}
        self._next_id = 1
        self._stop = threading.Event()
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
            while f"job_{self._next_id}" in self._jobs:
                self._next_id += 1
            job_id = f"job_{self._next_id}"
            self._next_id += 1
        self._jobs[job_id] = {
            'func': func,
            'interval': interval_seconds,
            'last_run': float('-inf'),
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
        self._stop = threading.Event()  # one per loop: a slow job's loop must not wake up again
        self._thread = threading.Thread(target=self._loop, args=(self._stop,), daemon=True)
        self._thread.start()

    def stop(self) -> None:
        """Stop the scheduler loop."""
        self._stop.set()
        if self._thread is not None:
            if self._thread is not threading.current_thread():  # a job may stop its scheduler
                self._thread.join(timeout=1.0)
            self._thread = None

    def _loop(self, stop: threading.Event) -> None:
        while not stop.is_set():
            for jid, info in list(self._jobs.items()):
                now = time.monotonic()
                if stop.is_set() or not info['active'] or now - info['last_run'] < info['interval']:
                    continue
                # Before the run: until 25 Dec 2026 only a run that succeeded was written down,
                # and an hourly job that failed ran again every 0.1 s.
                info['last_run'] = now
                try:
                    _execute_task(info['func'])
                except Exception as exc:
                    logger.warning("Error in cron job %s: %s", jid, exc)
            stop.wait(0.1)


__all__ = [
    'schedule', 'schedule_repeating', 'delay', 'async_delay',
    'ScheduledTask', 'Scheduler', 'CronScheduler',
    'schedule_with_id', 'schedule_repeating_with_id', 'cancel_task', 'cancel_all_tasks',
    'get_active_task_ids',
    'SchedulerError', 'TaskCancelledException',
]
