# Scheduler — Scenarios

Behavioral scenarios that any implementation of scheduler must satisfy.

---

## S1: schedule(fn, delay) executes fn after delay
fn is called once after the specified delay has elapsed.

## S2: Scheduled task can be cancelled before it fires
The handle returned by schedule provides a cancel operation that prevents fn from executing if called before the delay expires.

## S3: Cancelled task never executes
After cancellation, fn will not be called regardless of what happens afterward.

## S4: schedule(fn, 0) executes fn as soon as possible (not immediately synchronously)
A zero delay schedules fn for the next available execution slot, not inline within the current call stack.

## S5: Multiple scheduled tasks with same delay execute in scheduling order
When two tasks are scheduled with identical delays, the one scheduled first fires first.
