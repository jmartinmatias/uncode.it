"""
scheduler — Task Scheduling

Provides task scheduling functionality for delayed and repeating execution,
supporting both synchronous and asynchronous tasks.

Polling interval:
    ``CronScheduler._run_scheduler`` polls every **100 ms** (``time.sleep(0.1)``).
    This means jobs may fire up to 100 ms late.  For sub-millisecond accuracy,
    use ``schedule()`` / ``schedule_repeating()`` which rely on ``threading.Timer``.
"""

import asyncio
import logging
import threading
import time
from typing import Callable, Any, Awaitable, Union, Optional
from concurrent.futures import ThreadPoolExecutor

logger = logging.getLogger(__name__)

# Type aliases
Task = Union[Callable[[], Any], Callable[[], Awaitable[Any]]]
UnsubscribeFn = Callable[[], None]

class SchedulerError(Exception):
    """Base exception for scheduler errors."""
    pass

class TaskCancelledException(SchedulerError):
    """Exception raised when a task is cancelled."""
    pass

class ScheduledTask:
    """Represents a scheduled task."""
    
    def __init__(self, task: Task, delay_ms: float, repeating: bool = False):
        self.task = task
        self.delay_ms = delay_ms
        self.repeating = repeating
        self.cancelled = False
        self._timer = None
        self._future = None
    
    def cancel(self):
        """Cancel the scheduled task."""
        self.cancelled = True
        if self._timer:
            self._timer.cancel()
        if self._future:
            self._future.cancel()

def schedule(task: Task, delay_ms: float) -> ScheduledTask:
    """
    Schedule a task to run after a delay.
    
    Args:
        task: Function to execute (sync or async)
        delay_ms: Delay in milliseconds
        
    Returns:
        ScheduledTask that can be cancelled
        
    Example:
        >>> def my_task():
        ...     print("Task executed!")
        >>> scheduled = schedule(my_task, 5000)  # Execute after 5 seconds
        >>> # To cancel: scheduled.cancel()
    """
    scheduled_task = ScheduledTask(task, delay_ms)
    
    def execute_task():
        if scheduled_task.cancelled:
            return
        
        try:
            if asyncio.iscoroutinefunction(task):
                # Handle async task
                loop = None
                try:
                    loop = asyncio.get_running_loop()
                except RuntimeError:
                    # No event loop running, create new one
                    asyncio.run(task())
                else:
                    # Event loop is running, schedule the coroutine
                    loop.create_task(task())
            else:
                # Handle sync task
                task()
        except Exception as e:
            # In a real implementation, you might want proper logging
            logger.warning("Error in scheduled task: %s", e)
    
    # Schedule execution
    timer = threading.Timer(delay_ms / 1000.0, execute_task)
    scheduled_task._timer = timer
    timer.start()
    
    return scheduled_task

def schedule_repeating(task: Task, interval_ms: float) -> UnsubscribeFn:
    """
    Schedule a task to run repeatedly at intervals.
    
    Args:
        task: Function to execute repeatedly
        interval_ms: Interval in milliseconds
        
    Returns:
        Function to stop the repeating task
        
    Example:
        >>> def periodic_task():
        ...     print("Tick!")
        >>> unsubscribe = schedule_repeating(periodic_task, 1000)
        >>> # To stop: unsubscribe()
    """
    cancelled = {'value': False}
    
    def execute_repeating():
        if cancelled['value']:
            return
            
        try:
            if asyncio.iscoroutinefunction(task):
                # Handle async task
                try:
                    loop = asyncio.get_running_loop()
                    loop.create_task(task())
                except RuntimeError:
                    # No event loop running
                    asyncio.run(task())
            else:
                # Handle sync task
                task()
        except Exception as e:
            logger.warning("Error in repeating task: %s", e)
        
        # Schedule next execution if not cancelled
        if not cancelled['value']:
            timer = threading.Timer(interval_ms / 1000.0, execute_repeating)
            timer.start()
    
    # Start the first execution
    initial_timer = threading.Timer(interval_ms / 1000.0, execute_repeating)
    initial_timer.start()
    
    def unsubscribe():
        cancelled['value'] = True
    
    return unsubscribe

def delay(ms: float) -> None:
    """
    Simple synchronous delay.
    
    Args:
        ms: Delay in milliseconds
        
    Example:
        >>> delay(1000)  # Wait 1 second
    """
    time.sleep(ms / 1000.0)

async def async_delay(ms: float) -> None:
    """
    Asynchronous delay.
    
    Args:
        ms: Delay in milliseconds
        
    Example:
        >>> await async_delay(1000)  # Wait 1 second asynchronously
    """
    await asyncio.sleep(ms / 1000.0)

class Scheduler:
    """
    Advanced scheduler with more control over task execution.
    """
    
    def __init__(self):
        self._tasks = {}
        self._next_task_id = 1
        self._executor = ThreadPoolExecutor(max_workers=4)
    
    def schedule(self, task: Task, delay_ms: float, task_id: Optional[str] = None) -> str:
        """
        Schedule a task with optional ID for tracking.
        
        Args:
            task: Function to execute
            delay_ms: Delay in milliseconds
            task_id: Optional task identifier
            
        Returns:
            Task ID for tracking/cancellation
        """
        if task_id is None:
            task_id = str(self._next_task_id)
            self._next_task_id += 1
        
        scheduled_task = ScheduledTask(task, delay_ms)
        self._tasks[task_id] = scheduled_task
        
        def execute_with_cleanup():
            if task_id in self._tasks and not self._tasks[task_id].cancelled:
                try:
                    if asyncio.iscoroutinefunction(task):
                        # Submit async task to executor
                        future = self._executor.submit(asyncio.run, task())
                        scheduled_task._future = future
                    else:
                        task()
                except Exception as e:
                    logger.warning("Error in scheduled task %s: %s", task_id, e)
                finally:
                    # Clean up completed task
                    if task_id in self._tasks:
                        del self._tasks[task_id]
        
        timer = threading.Timer(delay_ms / 1000.0, execute_with_cleanup)
        scheduled_task._timer = timer
        timer.start()
        
        return task_id
    
    def schedule_repeating(self, task: Task, interval_ms: float, task_id: Optional[str] = None) -> str:
        """
        Schedule a repeating task with tracking.
        
        Args:
            task: Function to execute repeatedly
            interval_ms: Interval in milliseconds
            task_id: Optional task identifier
            
        Returns:
            Task ID for tracking/cancellation
        """
        if task_id is None:
            task_id = str(self._next_task_id)
            self._next_task_id += 1
        
        scheduled_task = ScheduledTask(task, interval_ms, repeating=True)
        self._tasks[task_id] = scheduled_task
        
        def execute_repeating():
            if task_id not in self._tasks or self._tasks[task_id].cancelled:
                return
                
            try:
                if asyncio.iscoroutinefunction(task):
                    future = self._executor.submit(asyncio.run, task())
                    scheduled_task._future = future
                else:
                    task()
            except Exception as e:
                logger.warning("Error in repeating task %s: %s", task_id, e)
            
            # Schedule next execution
            if task_id in self._tasks and not self._tasks[task_id].cancelled:
                timer = threading.Timer(interval_ms / 1000.0, execute_repeating)
                scheduled_task._timer = timer
                timer.start()
        
        # Start first execution
        initial_timer = threading.Timer(interval_ms / 1000.0, execute_repeating)
        scheduled_task._timer = initial_timer
        initial_timer.start()
        
        return task_id
    
    def cancel(self, task_id: str) -> bool:
        """
        Cancel a scheduled task.
        
        Args:
            task_id: Task identifier
            
        Returns:
            True if task was cancelled, False if not found
        """
        if task_id in self._tasks:
            self._tasks[task_id].cancel()
            del self._tasks[task_id]
            return True
        return False
    
    def cancel_all(self):
        """Cancel all scheduled tasks."""
        for task in self._tasks.values():
            task.cancel()
        self._tasks.clear()
    
    def get_active_tasks(self) -> list[str]:
        """Get list of active task IDs."""
        return list(self._tasks.keys())
    
    def shutdown(self):
        """Shutdown the scheduler and clean up resources."""
        self.cancel_all()
        self._executor.shutdown(wait=True)

# Global scheduler instance for convenience.
# Provides module-level schedule_with_id/cancel_task/etc. without requiring
# callers to instantiate their own Scheduler.  Create a local Scheduler()
# if you need isolated task namespaces.
_global_scheduler = Scheduler()

def schedule_with_id(task: Task, delay_ms: float, task_id: Optional[str] = None) -> str:
    """Schedule task using global scheduler with ID tracking."""
    return _global_scheduler.schedule(task, delay_ms, task_id)

def schedule_repeating_with_id(task: Task, interval_ms: float, task_id: Optional[str] = None) -> str:
    """Schedule repeating task using global scheduler with ID tracking."""
    return _global_scheduler.schedule_repeating(task, interval_ms, task_id)

def cancel_task(task_id: str) -> bool:
    """Cancel task using global scheduler."""
    return _global_scheduler.cancel(task_id)

def cancel_all_tasks():
    """Cancel all tasks in global scheduler."""
    _global_scheduler.cancel_all()

def get_active_task_ids() -> list[str]:
    """Get active task IDs from global scheduler."""
    return _global_scheduler.get_active_tasks()

# Cron-like scheduler for more advanced use cases
class CronScheduler:
    """
    Simple cron-like scheduler for recurring tasks.
    """
    
    def __init__(self):
        self._jobs = {}
        self._running = True
        self._thread = None
        
    def add_job(self, func: Callable, interval_seconds: int, job_id: str = None) -> str:
        """
        Add a job that runs at fixed intervals.
        
        Args:
            func: Function to execute
            interval_seconds: Interval in seconds
            job_id: Optional job identifier
            
        Returns:
            Job ID
        """
        if job_id is None:
            job_id = f"job_{len(self._jobs) + 1}"
        
        self._jobs[job_id] = {
            'func': func,
            'interval': interval_seconds,
            'last_run': 0,
            'active': True
        }
        
        return job_id
    
    def remove_job(self, job_id: str) -> bool:
        """Remove a job."""
        if job_id in self._jobs:
            del self._jobs[job_id]
            return True
        return False
    
    def start(self):
        """Start the cron scheduler."""
        if self._thread and self._thread.is_alive():
            return
            
        self._running = True
        self._thread = threading.Thread(target=self._run_scheduler, daemon=True)
        self._thread.start()
    
    def stop(self):
        """Stop the cron scheduler."""
        self._running = False
        if self._thread:
            self._thread.join()
    
    def _run_scheduler(self):
        """Internal scheduler loop."""
        while self._running:
            current_time = time.time()
            
            for job_id, job_info in self._jobs.items():
                if not job_info['active']:
                    continue
                    
                time_since_last = current_time - job_info['last_run']
                if time_since_last >= job_info['interval']:
                    try:
                        job_info['func']()
                        job_info['last_run'] = current_time
                    except Exception as e:
                        logger.warning("Error in cron job %s: %s", job_id, e)
            
            time.sleep(0.1)  # Check every 100ms

__all__ = [
    'schedule', 'schedule_repeating', 'delay', 'async_delay',
    'ScheduledTask', 'Scheduler', 'CronScheduler',
    'schedule_with_id', 'schedule_repeating_with_id', 'cancel_task', 'cancel_all_tasks',
    'get_active_task_ids',
    'SchedulerError', 'TaskCancelledException'
]