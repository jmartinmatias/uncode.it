# Defer — Scenarios

Behavioral scenarios that any implementation of defer must satisfy.

---

## S1: Deferred task does not execute at definition time
Calling defer schedules the task but does not run it; execution is postponed until the trigger fires.

## S2: Executes when trigger fires
When the associated trigger condition occurs, the deferred task is invoked.

## S3: Cancelled defer never executes
After cancellation, the task will not run even if the trigger fires.

## S4: Return value is a deferred handle, not the task result
defer returns a handle (cancellation token, promise, etc.) that represents the pending task, not its eventual result.

## S5: Multiple defers to same trigger execute in unspecified order unless chained
When multiple tasks are deferred to the same trigger, their relative execution order is not guaranteed unless explicit sequencing is applied.
