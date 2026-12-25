# SPEC: worker

## Purpose
Long-running async task processor with lifecycle management. The "background job" cell: starts, runs, reports progress, and can be stopped gracefully.

## Composed From (Level 2)
- `stream`: process incoming work items
- `result`: task outcomes
- `emitter`: progress and lifecycle events
- `circuit-breaker`: self-protection on repeated failures

## Interface (pseudocode)
```
worker(taskFn, options?) → Worker

Options:
  concurrency: number (default 1)
  retries: number (default 0)
  timeout: number (optional, per-task)
  onProgress: (progress) → void

worker.start()             → void
worker.stop()              → Promise<void>  (graceful: finish current, don't start new)
worker.kill()              → void            (immediate: abort current)
worker.submit(task)        → Promise<Result<T, E>>
worker.status()            → 'idle' | 'running' | 'stopping' | 'stopped'
worker.metrics()           → { completed, failed, pending, avgDuration }
worker.on(event, fn)       → unsubscribe

Events: 'task:start', 'task:complete', 'task:error', 'worker:start', 'worker:stop'
```

## Behavior
- start() begins processing submitted tasks
- submit() queues a task, returns promise that resolves when that task completes
- stop() finishes currently running tasks, rejects queued tasks
- kill() aborts everything immediately: a task it answered is not tried again
- Concurrency: processes up to N tasks simultaneously
- Retry: failed tasks retry up to N times before returning error
- A Python task that raises `CancelledError` because something it waited for was cancelled has failed like any other
- onProgress may be async (TypeScript, Python): the task does not wait for it, and its error is dropped
- Timeout: per-task timeout, exceeded tasks are cancelled
- Metrics track throughput and error rates
- Worker can be restarted after stop (not after kill)
- Submit before start: tasks queue and process when started

## Rules proved (24 Nov 2026)
Proved in Lean about a model (`worker_*` in `proofs/lean/Uncode/Level3.lean`): a small machine driven by events (start, stop, kill, a task is submitted, a waiting task begins, a running task finishes). Running tasks are counted, not named. The code is tested against these rules, not proved. Time, timeouts, events to listeners and what a task does are outside the model.

- **Never more than the limit run at once,** whatever happens.
- **No task is lost and none is counted twice.** The tasks waiting, running, completed, failed and turned away always add up to exactly the tasks submitted. So the counts never claim more than was asked.
- **A waiting task begins only while the worker is running:** not before start, not while stopping, not after.
- **Tasks begin in the order they were submitted.**
- **A stopped worker has nothing running and nothing waiting:** stop does not come back early.
- **A stopping worker becomes stopped exactly when its last running task finishes,** however that task ends.
- **A stopped worker can be started again.**
- **Kill is for good.** Nothing is left running or waiting, and afterwards nothing starts the worker again, runs a task or changes what it completed.
- **One task is tried at least once and at most `retries + 1` times** (from the level 1 retry).

### What the pseudocode leaves open (added after the second outside use, 25 Nov 2026)
In Python (`uncode.worker`):
- `worker(task_fn, concurrency=1, retries=0, timeout_ms=None, on_progress=None)`; `start()`, `await stop()`, `kill()`, `await submit(task)`, `status()`, `metrics()`, `on(event, fn)`.
- `submit` gives `Ok(value)` or `Err(error)`; it does not raise. Test it with `is_ok` / `is_err` from `uncode.result`.
- **A task that blocks holds the whole worker.** The worker runs on one event loop: a task function that waits without `await` (a file lock, a long computation, the keeper's `act`) lets nothing else run, whatever `concurrency` says. Put such work in a thread: `await asyncio.to_thread(...)`.
- **Around the keeper's `act`, leave `retries` at 0.** A failure recorded by `act` is final, so a second try from the worker is always refused. Ask the keeper for several tries instead.
- **A timeout around `act` does not stop the effect.** The submitter is answered, the thread carries on, and the effect still happens (see "Not stopped, only abandoned").

### Rules added for what reading had found (25 Nov 2026)
Three of the faults found by reading the code were things the model could say and had not. They are now rules, on the same model.
- **A stop always ends.** From a worker that is idle or running, after `stop` and the end of each running task, however each ends, the worker is stopped. Nobody waits on `stop` for ever.
- **A stop does not disturb what is running.** The running tasks and the counts are as they were, and a task that finishes well while the worker is stopping still counts as completed.
- **Everyone is answered in the end.** Once the worker is stopped or killed, every task ever submitted was completed, failed or turned away, in whatever order start, stop, kill and submit were called. A killed worker, like a stopped one, has nothing running and nothing waiting.
- **A limit of zero runs nothing, ever.** This is why the code treats a limit below one as one.

In each language a test now makes the calls in 40 random orders and checks that nobody is left waiting. It found nothing new.

Two reading-found faults stay outside the model, because they are about things it does not have: a progress callback that fails (the model has no callbacks) and a timeout that must hold for a task that ignores it (the model has no time). They are covered by tests only.

### The code against the definition itself (29 Nov 2026)
The rules are about `Uncode.L3.wStep`. `scripts/worker_diff.py` runs that definition, through Lean's
interpreter (`proofs/lean/diff/WorkerDiff.lean`), beside the worker in Python, TypeScript and Go:
a limit of 1 to 3, no retries, tasks the test ends by hand (oldest running first), and up to 16
starts, stops, kills, submits, oks and fails. After every event: the status, how many wait, how
many run, how many completed, failed and were turned away. In the test suite: 400 cases, about
3,500 events, all three agree. Four faults planted in the Python worker were caught: one more
running than the limit (72 of 400 cases disagreed), a killed worker starting again (47), a task
submitted while stopping turned away at once (18), a stopping worker beginning waiting tasks (18).
Bridged, and said plainly: the code begins tasks by itself while there is room, so the model is
given `begin` after every event until nothing more can begin; a killed worker calls itself
stopped in the code; and Go's `Pending` counts the running tasks too (below), so the Go runner
takes them off.

### Fixed (each was reproduced before the fix)
- **All three languages: a killed worker started again.** This file says "not after kill".
- **TypeScript and Go: `kill` did not abort the running task.** TypeScript let it run on and counted it completed after the kill. Go waited inside `Kill` until the task came back and counted it. Now the running task's submitter gets an error at once and whatever the task gives later counts for nothing. (Python already did this.)
- **Go: `Stop` was not graceful.** It cancelled the running tasks and then ran the waiting ones, already cancelled. Now running tasks finish undisturbed and waiting ones are turned away.
- **Go: the timeout held only for tasks that watch their context.** Now the limit holds for any task.
- **Python: a plain function that hands back async work was answered with the un-run coroutine.** It is now waited for.

### Choices made where this spec was silent
- **`stop` on a worker that was never started** turns away what is waiting and leaves it stopped (TypeScript did this; Python and Go did nothing and the waiting tasks were never answered). The same for `Kill` in Go.
- **A task submitted while the worker is stopping** is turned away when the worker becomes stopped (Go never answered it).
- **`kill` while stopping** lets `stop()` come back (TypeScript left it waiting for ever) and says "stopped" once (Python said it twice).
- **A concurrency of 0, a negative one or not-a-number means one at a time;** a fraction is rounded down (TypeScript and Python ran nothing, for ever).
- **A negative `retries` still means one attempt** (Python and Go did not run the task at all; Go answered Ok).
- **A progress callback or listener that fails does not lose the task** (TypeScript: the submit never answered; Python: the whole worker stopped working).
- **Go: a task that panics is a failed task** (`ErrTaskPanicked`), not the end of the program.
- **Go: when the context given to `Stop` runs out, `Stop` comes back but the worker is still stopping,** and becomes stopped when its last task finishes. Before, it was called stopped while tasks were still running.

### Not stopped, only abandoned
A task that is killed or that times out is answered at once, but its work cannot always be interrupted: a TypeScript promise cannot be cancelled, a Python thread cannot be stopped, a Go function that does not watch its context runs on. What it gives later is dropped. One consequence is measured and not fixed: in TypeScript, with a timeout and retries, the next attempt starts while the abandoned one is still running, so more than `concurrency` pieces of the caller's work can be going at once (3 at a limit of 1 in a test). The worker's own count of running tasks stays within the limit.

### Still different between languages, not changed
- **`pending` counts waiting tasks in TypeScript and Python, waiting plus running in Go.**
- **`avgDuration` is over completed tasks in TypeScript and Python, over completed and failed in Go.**
- **Go has per-task options and typed callbacks instead of `on(event, fn)`; Python's events carry `{task, result}` records, TypeScript's the bare value.**
- **The spec lists `stream` and `circuit-breaker` under "Composed From"; none of the three uses them.**

Rust and lunna hold the model: the machine, one event at a time.
