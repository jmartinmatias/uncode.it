"""
Test suite for scheduler primitive - Task Scheduling
"""

import pytest
import time
import asyncio
from scheduler import (
    schedule, schedule_repeating, delay, async_delay,
    Scheduler, CronScheduler, TaskCancelledException,
    schedule_with_id, schedule_repeating_with_id, cancel_task, cancel_all_tasks, get_active_task_ids,
)

class TestBasicScheduling:
    """Test basic scheduling functionality."""
    
    def test_should_schedule_task_with_delay(self):
        executed = {'value': False}
        
        def test_task():
            executed['value'] = True
        
        schedule(test_task, 100)  # 100ms delay
        
        # Should not execute immediately
        assert executed['value'] is False
        
        # Wait for execution
        time.sleep(0.2)
        assert executed['value'] is True
    
    def test_should_allow_task_cancellation(self):
        executed = {'value': False}
        
        def test_task():
            executed['value'] = True
        
        scheduled = schedule(test_task, 200)
        scheduled.cancel()  # Cancel before execution
        
        time.sleep(0.3)
        assert executed['value'] is False
    
    def test_should_handle_repeating_tasks(self):
        execution_count = {'value': 0}
        
        def repeating_task():
            execution_count['value'] += 1
        
        unsubscribe = schedule_repeating(repeating_task, 50)
        
        # Wait for multiple executions
        time.sleep(0.2)
        unsubscribe()
        
        count_after_stop = execution_count['value']
        assert count_after_stop >= 2  # Should execute multiple times
        
        # Wait a bit more and verify it stopped
        time.sleep(0.1)
        assert execution_count['value'] == count_after_stop
    
    def test_should_handle_synchronous_delay(self):
        start_time = time.time()
        delay(100)  # 100ms delay
        end_time = time.time()
        
        duration = (end_time - start_time) * 1000
        assert 90 <= duration <= 200  # Allow some tolerance
    
    @pytest.mark.asyncio
    async def test_should_handle_async_delay(self):
        start_time = time.time()
        await async_delay(100)
        end_time = time.time()
        
        duration = (end_time - start_time) * 1000
        assert 90 <= duration <= 200

class TestSchedulerClass:
    """Test the Scheduler class."""
    
    def test_should_schedule_with_id_tracking(self):
        scheduler = Scheduler()
        executed = {'value': False}
        
        def test_task():
            executed['value'] = True
        
        task_id = scheduler.schedule(test_task, 100, 'test_task')
        
        assert task_id == 'test_task'
        assert 'test_task' in scheduler.get_active_tasks()
        
        time.sleep(0.2)
        assert executed['value'] is True
        # Task should be cleaned up after execution
        assert 'test_task' not in scheduler.get_active_tasks()
    
    def test_should_cancel_task_by_id(self):
        scheduler = Scheduler()
        executed = {'value': False}
        
        def test_task():
            executed['value'] = True
        
        task_id = scheduler.schedule(test_task, 200)
        assert scheduler.cancel(task_id) is True
        
        time.sleep(0.3)
        assert executed['value'] is False
    
    def test_should_handle_multiple_tasks(self):
        scheduler = Scheduler()
        results = {'task1': False, 'task2': False}
        
        def task1():
            results['task1'] = True
        
        def task2():
            results['task2'] = True
        
        scheduler.schedule(task1, 100)
        scheduler.schedule(task2, 150)
        
        assert len(scheduler.get_active_tasks()) == 2
        
        time.sleep(0.25)
        
        assert results['task1'] is True
        assert results['task2'] is True
    
    def test_should_cancel_all_tasks(self):
        scheduler = Scheduler()
        
        def dummy_task():
            pass
        
        scheduler.schedule(dummy_task, 1000, 'task1')
        scheduler.schedule(dummy_task, 1000, 'task2')
        
        assert len(scheduler.get_active_tasks()) == 2
        
        scheduler.cancel_all()
        
        assert len(scheduler.get_active_tasks()) == 0

class TestCronScheduler:
    """Test cron-like scheduler functionality."""
    
    def test_should_run_jobs_at_intervals(self):
        cron = CronScheduler()
        execution_count = {'value': 0}
        
        def periodic_job():
            execution_count['value'] += 1
        
        cron.add_job(periodic_job, 0.1, 'test_job')  # Every 100ms
        cron.start()
        
        time.sleep(0.35)  # Should execute ~3 times
        cron.stop()
        
        assert execution_count['value'] >= 2
    
    def test_should_remove_jobs(self):
        cron = CronScheduler()
        execution_count = {'value': 0}
        
        def job():
            execution_count['value'] += 1
        
        job_id = cron.add_job(job, 0.1)
        cron.start()
        
        time.sleep(0.15)  # Let it run once
        cron.remove_job(job_id)
        
        count_after_removal = execution_count['value']
        time.sleep(0.2)  # Wait more
        
        # Should not increase after removal
        assert execution_count['value'] == count_after_removal
        
        cron.stop()

class TestAsyncTasks:
    """Test async task scheduling."""
    
    @pytest.mark.asyncio
    async def test_should_handle_async_scheduled_tasks(self):
        executed = {'value': False}
        
        async def async_task():
            await asyncio.sleep(0.01)
            executed['value'] = True
        
        schedule(async_task, 100)
        
        # Wait for execution
        await asyncio.sleep(0.2)
        assert executed['value'] is True

class TestErrorHandling:
    """Test error handling in scheduled tasks."""
    
    def test_should_handle_task_exceptions(self):
        executed_after_error = {'value': False}
        
        def failing_task():
            raise ValueError("Task failed")
        
        def working_task():
            executed_after_error['value'] = True
        
        # Schedule failing task
        schedule(failing_task, 50)
        
        # Schedule working task after failing one
        schedule(working_task, 100)
        
        time.sleep(0.2)
        
        # Working task should still execute despite first task failing
        assert executed_after_error['value'] is True
    
    def test_should_handle_repeating_task_exceptions(self):
        execution_count = {'value': 0}
        
        def failing_repeating_task():
            execution_count['value'] += 1
            if execution_count['value'] < 3:
                raise RuntimeError("Intentional error")
        
        unsubscribe = schedule_repeating(failing_repeating_task, 50)
        
        time.sleep(0.2)
        unsubscribe()
        
        # Should have tried multiple times despite errors
        assert execution_count['value'] >= 2

class TestComplexScenarios:
    """Test complex scheduling scenarios."""
    
    def test_batch_job_processing(self):
        """Test scheduling batch jobs with dependencies."""
        results = []
        
        def job1():
            results.append("job1")
        
        def job2():
            results.append("job2")
        
        def job3():
            results.append("job3")
        
        # Schedule jobs with increasing delays
        schedule(job1, 50)
        schedule(job2, 100) 
        schedule(job3, 150)
        
        time.sleep(0.25)
        
        assert results == ["job1", "job2", "job3"]
    
    def test_cleanup_operations(self):
        """Test periodic cleanup operations."""
        cleanup_count = {'value': 0}
        
        def cleanup_task():
            cleanup_count['value'] += 1
            # Simulate cleanup work
            time.sleep(0.01)
        
        # Schedule cleanup every 80ms
        unsubscribe = schedule_repeating(cleanup_task, 80)
        
        time.sleep(0.3)  # Let it run several times
        unsubscribe()
        
        assert cleanup_count['value'] >= 3
    
    def test_heartbeat_monitoring(self):
        """Test heartbeat/health check scheduling."""
        health_checks = []
        
        def health_check():
            health_checks.append(time.time())
        
        # Schedule health check every 60ms
        unsubscribe = schedule_repeating(health_check, 60)
        
        time.sleep(0.25)
        unsubscribe()
        
        # Verify timing consistency
        assert len(health_checks) >= 3
        
        if len(health_checks) >= 2:
            intervals = [health_checks[i] - health_checks[i-1] 
                        for i in range(1, len(health_checks))]
            avg_interval = sum(intervals) / len(intervals)
            assert 0.05 <= avg_interval <= 0.08  # Around 60ms +/- tolerance

class TestPerformanceAndLimits:
    """Test performance characteristics and limits."""
    
    def test_should_handle_many_one_time_tasks(self):
        """Test scheduling many tasks."""
        execution_count = {'value': 0}
        
        def increment():
            execution_count['value'] += 1
        
        # Schedule 20 tasks
        for i in range(20):
            schedule(increment, 50 + i)  # Slight stagger
        
        time.sleep(0.2)
        
        assert execution_count['value'] == 20
    
    def test_should_handle_rapid_cancellations(self):
        """Test rapid scheduling and cancellation."""
        scheduler = Scheduler()
        
        def dummy():
            pass
        
        # Schedule and immediately cancel many tasks
        for i in range(10):
            task_id = scheduler.schedule(dummy, 1000)
            scheduler.cancel(task_id)
        
        assert len(scheduler.get_active_tasks()) == 0
    
    def test_scheduler_cleanup(self):
        """Test scheduler resource cleanup."""
        scheduler = Scheduler()
        
        def dummy():
            pass
        
        # Add some tasks
        for i in range(5):
            scheduler.schedule(dummy, 50 * i)
        
        time.sleep(0.3)  # Let tasks complete
        
        # All tasks should be cleaned up automatically
        assert len(scheduler.get_active_tasks()) == 0
        
        scheduler.shutdown()

class TestEdgeCases:
    """Test edge cases and boundary conditions."""
    
    def test_should_handle_zero_delay(self):
        executed = {'value': False}
        
        def immediate_task():
            executed['value'] = True
        
        schedule(immediate_task, 0)
        
        # Should execute very quickly
        time.sleep(0.05)
        assert executed['value'] is True
    
    def test_should_handle_very_short_intervals(self):
        """Test with very short repeat intervals."""
        execution_count = {'value': 0}
        
        def fast_task():
            execution_count['value'] += 1
        
        unsubscribe = schedule_repeating(fast_task, 10)  # 10ms interval
        
        time.sleep(0.1)
        unsubscribe()
        
        # Should execute several times
        assert execution_count['value'] >= 5
    
    def test_should_handle_task_that_takes_longer_than_interval(self):
        """Test repeating task that takes longer than its interval."""
        execution_count = {'value': 0}
        
        def slow_task():
            execution_count['value'] += 1
            time.sleep(0.08)  # 80ms task
        
        unsubscribe = schedule_repeating(slow_task, 50)  # 50ms interval
        
        time.sleep(0.25)
        unsubscribe()
        
        # Should still execute multiple times, though possibly overlapped
        assert execution_count['value'] >= 2

class TestProvedRules:
    """Rules proved in Lean (scheduler section of proofs/lean/Uncode/Level2.lean; the one-time
    rules come from the level 1 defer proofs), about a model. These tests hold this code to them.
    """

    def test_not_cancelled_the_task_runs_exactly_once_never_early_and_its_result_can_be_read(self):
        runs = []
        start = time.monotonic()
        st = schedule(lambda: runs.append(time.monotonic() - start) or 7, 30)
        assert st.result(timeout=1) == 7
        time.sleep(0.05)
        assert len(runs) == 1 and runs[0] >= 0.029

    def test_the_tasks_own_error_comes_out_of_result(self):
        def boom():
            raise KeyError("id")

        st = schedule(boom, 5)
        with pytest.raises(KeyError):
            st.result(timeout=1)

    def test_cancelled_in_time_the_task_never_runs_and_the_waiter_is_told_at_once(self):
        runs = []
        start = time.monotonic()
        st = schedule(lambda: runs.append(1), 300)
        st.cancel()
        st.cancel()
        with pytest.raises(TaskCancelledException):
            st.result(timeout=1)
        assert time.monotonic() - start < 0.1
        time.sleep(0.35)
        assert runs == []

    def test_cancelled_is_reported_only_when_the_task_did_not_run(self):
        def slow():
            time.sleep(0.05)
            return 42

        st = schedule(slow, 5)
        time.sleep(0.025)
        st.cancel()  # the task is running by now
        assert st.result(timeout=1) == 42
        assert st.cancelled is False

    def test_a_plain_function_that_hands_back_async_work_has_it_run(self):
        ran = []

        async def work():
            ran.append(1)
            return "done"

        st = schedule(lambda: work(), 5)
        assert st.result(timeout=1) == "done"
        assert ran == [1]

    def test_a_repeating_task_runs_on_the_interval_also_when_a_run_is_slow(self):
        # Until 24 Nov 2026 the next run was timed from the end of the last one:
        # this ran every 70 ms, 7 times in half a second.
        stamps = []
        start = time.monotonic()
        stop = schedule_repeating(lambda: (stamps.append(time.monotonic() - start), time.sleep(0.03)), 40)
        time.sleep(0.5)
        stop()
        assert 11 <= len(stamps) <= 12
        assert all((k + 1) * 0.040 - 0.002 <= at < (k + 1) * 0.040 + 0.025 for k, at in enumerate(stamps))

    def test_nothing_runs_after_the_cancel_and_an_early_cancel_means_it_never_runs(self):
        early, later = [], []
        stop_early = schedule_repeating(lambda: early.append(1), 40)
        stop_early()
        stop_later = schedule_repeating(lambda: later.append(1), 20)
        time.sleep(0.07)
        stop_later()
        at_cancel = len(later)
        time.sleep(0.07)
        assert early == [] and at_cancel >= 2 and len(later) == at_cancel


# ─── Scheduler.schedule_repeating, untested until 29 Nov 2026 ───

def test_the_scheduler_class_keeps_the_interval_whatever_a_run_takes():
    import time as _t
    starts = []
    s = Scheduler()

    def slow():
        starts.append(_t.monotonic())
        _t.sleep(0.03)

    tid = s.schedule_repeating(slow, 40)
    _t.sleep(0.45)
    s.cancel(tid)
    gaps = [b - a for a, b in zip(starts, starts[1:])]
    # about 40 ms apart (it was 70 ms: each run was timed from the end of the last)
    assert len(starts) >= 8 and sum(gaps) / len(gaps) < 0.055, gaps
    n = len(starts)
    _t.sleep(0.1)
    assert len(starts) == n and tid not in s.get_active_tasks()  # cancel stops it
    s.shutdown()


def test_the_module_ids_schedule_and_cancel():
    import time as _t
    ran = []
    tid = schedule_repeating_with_id(lambda: ran.append(1), 20, task_id="beat")
    assert tid == "beat" and "beat" in get_active_task_ids()
    _t.sleep(0.07)
    assert cancel_task("beat") is True and cancel_task("beat") is False
    n = len(ran)
    _t.sleep(0.06)
    assert n >= 2 and len(ran) == n
    schedule_with_id(lambda: ran.append(2), 1000, task_id="later")
    cancel_all_tasks()
    assert get_active_task_ids() == []
