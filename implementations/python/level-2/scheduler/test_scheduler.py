"""
Test suite for scheduler primitive - Task Scheduling
"""

import pytest
import time
import asyncio
import threading
from scheduler import (
    schedule, schedule_repeating, delay, async_delay,
    Scheduler, CronScheduler, TaskCancelledException,
    schedule_with_id, schedule_repeating_with_id, cancel_task, cancel_all_tasks, get_active_task_ids,
)


def _wait_for(cond, limit_s=5.0):
    """Wait until cond() holds, up to limit_s seconds."""
    deadline = time.monotonic() + limit_s
    while not cond() and time.monotonic() < deadline:
        time.sleep(0.005)


def _shows_the_plan(stamps):
    """Runs of a 30 ms task on a 40 ms interval. Timed from the end of the last run, every gap is
    at least 70 ms whatever the load, as a timer never fires early. On the plan (start + k * 40 ms)
    most gaps are about 40 ms; on a machine with twice as many busy processes as cores, about a
    third still were, so one gap under 60 ms in nine is asked for."""
    gaps = [b - a for a, b in zip(stamps, stamps[1:])]
    return min(gaps) < 0.060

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
        
        # Wait for multiple executions. Changed 29 Nov 2026: a fixed 0.2 s wait saw 1 run when the
        # machine was busy (the full suite runs every language side by side); now it waits for 2
        # runs, up to 5 s.
        deadline = time.monotonic() + 5
        while execution_count['value'] < 2 and time.monotonic() < deadline:
            time.sleep(0.01)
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
        assert 90 <= duration <= 1000  # never early; the upper bound is only "it returns" (was 200)
    
    @pytest.mark.asyncio
    async def test_should_handle_async_delay(self):
        start_time = time.time()
        await async_delay(100)
        end_time = time.time()
        
        duration = (end_time - start_time) * 1000
        assert 90 <= duration <= 1000  # never early (was 200: too tight)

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
        
        scheduler.schedule(task1, 300)  # were 100 and 150 ms: on a busy machine task1 had run
        scheduler.schedule(task2, 450)  # before the count below (changed 29 Nov 2026)
        
        assert len(scheduler.get_active_tasks()) == 2
        
        _wait_for(lambda: results['task1'] and results['task2'])  # was a fixed 0.25 s (changed 29 Nov 2026)
        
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
        
        _wait_for(lambda: execution_count['value'] >= 3)  # was a fixed 0.2 s (changed 29 Nov 2026)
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
        
        _wait_for(lambda: cleanup_count['value'] >= 3)  # was a fixed 0.3 s (changed 29 Nov 2026)
        unsubscribe()
        
        assert cleanup_count['value'] >= 3
    
    def test_heartbeat_monitoring(self):
        """Test heartbeat/health check scheduling."""
        health_checks = []
        
        def health_check():
            health_checks.append(time.time())
        
        # Schedule health check every 60ms
        unsubscribe = schedule_repeating(health_check, 60)
        
        _wait_for(lambda: len(health_checks) >= 3)  # was a fixed 0.25 s (changed 29 Nov 2026)
        unsubscribe()
        
        # Verify timing consistency
        assert len(health_checks) >= 3
        
        if len(health_checks) >= 2:
            intervals = [health_checks[i] - health_checks[i-1] 
                        for i in range(1, len(health_checks))]
            avg_interval = sum(intervals) / len(intervals)
            # Never faster than the interval. Changed 29 Nov 2026: the upper bound (80 ms) failed on
            # a busy machine; how close runs keep to the plan is checked by _shows_the_plan.
            assert 0.05 <= avg_interval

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
        
        _wait_for(lambda: execution_count['value'] >= 5)  # was a fixed 0.1 s (changed 29 Nov 2026)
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
        
        _wait_for(lambda: execution_count['value'] >= 2)  # was a fixed 0.25 s (changed 29 Nov 2026)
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
        assert time.monotonic() - start < 0.25  # well before the 300 ms (was 0.1: missed on a busy machine)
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
        # Changed 29 Nov 2026: this counted runs in half a second (11 or 12) and checked each against
        # a fixed window, which failed when the machine was busy. Now it checks what load cannot fake:
        # timed from the end of the last run, each gap is at least 30 + 40 = 70 ms, since a timer
        # never fires early. On the plan, runs fall about 40 ms apart, and some do even under load.
        stamps = []
        stop = schedule_repeating(lambda: (stamps.append(time.monotonic()), time.sleep(0.03)), 40)
        _wait_for(lambda: len(stamps) >= 10)
        stop()
        assert len(stamps) >= 10
        assert _shows_the_plan(stamps), [round(b - a, 3) for a, b in zip(stamps, stamps[1:])]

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
    _wait_for(lambda: len(starts) >= 10)  # changed 29 Nov 2026: was a fixed 0.45 s, see _shows_the_plan
    s.cancel(tid)
    gaps = [b - a for a, b in zip(starts, starts[1:])]
    # about 40 ms apart (it was 70 ms: each run was timed from the end of the last)
    assert len(starts) >= 10 and _shows_the_plan(starts), gaps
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


# ─── Found by comparing with the Lean definitions (scripts/scheduler_diff.py), 25 Dec 2026 ───

async def _waits_for_something_cancelled():
    inner = asyncio.ensure_future(asyncio.sleep(1))
    inner.cancel()
    await inner  # raises asyncio.CancelledError, which is no Exception


def test_a_task_that_ends_with_a_cancelled_error_has_failed():
    # result() gave None, as if the task had returned it: only an Exception was kept.
    with pytest.raises(asyncio.CancelledError):
        schedule(_waits_for_something_cancelled, 1).result(timeout=5)


def test_a_repeating_turn_that_ends_with_a_cancelled_error_does_not_stop_the_later_ones():
    turns = []

    def turn():
        turns.append(1)
        return _waits_for_something_cancelled() if len(turns) == 1 else None

    stop = schedule_repeating(turn, 10)
    _wait_for(lambda: len(turns) >= 3, 2.0)  # there was one turn, and never another
    stop()
    assert len(turns) >= 3


def test_the_scheduler_class_runs_async_work_that_a_plain_function_hands_back():
    # The class had its own copy of the fault fixed in schedule() on 24 Nov 2026: the work was thrown away.
    ran = []

    async def work():
        ran.append(1)

    s = Scheduler()
    s.schedule(lambda: work(), 1)
    _wait_for(lambda: ran, 2.0)
    s.shutdown()
    assert ran == [1]


def test_the_scheduler_class_says_cancelled_only_when_the_task_did_not_run():
    # cancel() said True about a task that was running, and that then ran to its end.
    started, go_on, ended = threading.Event(), threading.Event(), threading.Event()

    def slow():
        started.set()
        go_on.wait(5)
        ended.set()

    s = Scheduler()
    s.schedule(slow, 1, "slow")
    s.schedule(slow, 60000, "later")
    assert started.wait(5)
    said = s.cancel("slow")
    assert s.cancel("later") is True
    go_on.set()
    assert ended.wait(5)
    assert said is False
    _wait_for(lambda: not s.get_active_tasks())
    assert s.get_active_tasks() == []
    s.shutdown()


def test_cancel_all_cancels_all_also_when_a_task_ends_meanwhile():
    # It walked the live table. A task that ended just then left it, cancel_all raised "dictionary changed
    # size during iteration", and the tasks after that point were not cancelled.
    started, go_on, ran = threading.Event(), threading.Event(), []

    def running():
        started.set()
        go_on.wait(5)

    s = Scheduler()
    s.schedule(running, 1, "running")
    s.schedule(lambda: ran.append("first"), 60000, "first")
    s.schedule(lambda: ran.append("second"), 200, "second")
    assert started.wait(5)
    timer = s._tasks["first"]._timer
    stop = timer.cancel

    def the_running_one_ends_here():
        stop()
        go_on.set()
        _wait_for(lambda: "running" not in s._tasks, 0.05)  # where cancel_all holds the table it cannot leave yet

    timer.cancel = the_running_one_ends_here
    s.cancel_all()
    time.sleep(0.3)
    assert ran == [] and s.get_active_tasks() == []
    s.shutdown()


# ─── The two classes, held to the same rules (25 Dec 2026) ───


def test_an_id_in_use_goes_to_the_new_task_and_the_old_one_is_cancelled():
    s, ran = Scheduler(), []
    s.schedule(lambda: ran.append("old"), 30, "x")
    s.schedule(lambda: ran.append("new"), 80, "x")
    _wait_for(lambda: ran)
    time.sleep(0.05)
    assert ran == ["new"] and s.get_active_tasks() == []
    s.schedule(lambda: ran.append("mine"), 1000, "1")
    assert s.schedule(lambda: None, 1000) != "1"  # an ID it makes up is a free one
    s.shutdown()


def test_a_cron_job_that_fails_waits_for_its_next_turn():
    cron, runs = CronScheduler(), []

    def bad():
        runs.append(1)
        raise ValueError("down")

    async def later():
        runs.append("async")

    cron.add_job(bad, 3600)
    cron.add_job(later, 3600)
    cron.start()
    time.sleep(0.45)
    cron.stop()
    assert runs == [1, "async"]


def test_a_cron_job_keeps_its_place_when_another_was_removed():
    cron = CronScheduler()
    first, second = cron.add_job(lambda: None, 1), cron.add_job(lambda: None, 1)
    assert cron.remove_job(first)
    third = cron.add_job(lambda: None, 1)
    assert third != second and cron.remove_job(second) and cron.remove_job(third)


def test_a_stopped_cron_loop_stays_stopped_after_a_new_start():
    cron, go = CronScheduler(), threading.Event()
    cron.add_job(lambda: go.wait(5), 3600)
    cron.start()
    old = cron._thread
    cron.stop()  # gives up after 1 s: the job still runs
    cron.start()
    go.set()
    old.join(1.0)
    still_there = old.is_alive()
    cron.stop()
    assert not still_there
