---
reviewed: 2026-03-27
---

# Worker — Reasoning Pattern

## Pattern
Background task processing with lifecycle management — delegating long-running work to a managed process that can be started, stopped, monitored, and scaled.

## Structure
```
Given: Long-running or computationally expensive tasks that shouldn't block the main flow
Apply: Delegate to a managed worker with lifecycle controls, progress reporting, and failure handling
Yield: Background processing with full visibility and graceful shutdown capability
```

## When to Use
- When tasks take too long to run synchronously in the main reasoning flow
- When you need to process a stream of tasks with controlled concurrency
- When tasks need to be cancellable and their progress observable
- When failure in background work shouldn't crash the main process

## How It Works
1. Define the worker: what task function does it run? With what concurrency?
2. Start the worker: it begins accepting and processing submitted tasks
3. Submit tasks: each returns a promise that resolves when that specific task completes
4. Monitor: check status, metrics (completed, failed, pending, average duration)
5. Stop gracefully: finish current tasks, reject new ones, resolve when drained
6. Kill if needed: abort immediately when graceful isn't an option

## Example
You're running a data migration project with 10,000 records to process.

- **Define:** worker(migrateRecord, { concurrency: 5, retries: 2, timeout: 30000 })
- **Start:** worker.start() — the worker is ready to accept records
- **Submit:** for each of the 10,000 records, worker.submit(record). Each returns a promise.
- **Progress:** worker.metrics() returns { completed: 4250, failed: 12, pending: 5738, avgDuration: 450ms }
- **Monitor events:** worker.on('task:error', (task, err) => logFailure(task, err))
- **Graceful stop:** At 5pm, worker.stop(). Finishes the 5 currently running migrations, rejects the remaining 2000 queued ones, and resolves when done.
- **Resume tomorrow:** Start a new worker, submit the remaining records.

Without worker-thinking, you'd either process records sequentially (too slow), blast all 10,000 concurrently (overwhelm the system), or build ad-hoc concurrency management (reinventing the worker pattern poorly).

## Failure Modes
- Concurrency too high: overwhelming the system being worked against
- Concurrency too low: underutilizing available capacity, taking too long
- No timeout: stuck tasks hold a concurrency slot forever
- Orphaned work: killing a worker without tracking which tasks were in-flight
- Zombie worker: a worker that's "running" but not actually processing anything

## Composes With
- **Queue** — Workers often consume from a queue of pending tasks
- **Stream** — Process a stream of work items through the worker
- **Result** — Each task returns Ok(result) or Err(error)
- **Circuit breaker** — If tasks fail repeatedly, the worker circuit-breaks to protect the target system
- **Emitter** — Lifecycle and task events for monitoring and dashboards
- **Pool** — Workers themselves can be pooled for multi-type task processing

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`worker_*`) about a model; implementations are tested against them.
- **Never more hands at work than you allowed.**
- **Every job handed in is somewhere: waiting, in hand, done, failed, or turned away.** The numbers always add up.
- **Nothing new is picked up unless the shift is on.**
- **"Stopped" means the bench is clear.**
- **Stop lets people finish; kill does not, and kill is for good.**
- **Whoever handed in a job gets an answer in the end,** whatever order things were called in.

## Antidote
Workers add operational complexity: lifecycle management, monitoring, failure recovery. If the task is quick enough to run inline, a worker is over-engineering. Also, workers create temporal decoupling — the result isn't available immediately. If the caller needs the result right now to proceed, a worker forces awkward waiting. Use workers for genuinely long-running, independently completable tasks, not for everything that "might be slow."
