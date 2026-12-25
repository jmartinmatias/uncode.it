# 063 · worker

Level 3 (Components) · family: Flow of work · introduced 2026-03-03

## What it is

Long-running async task processor with lifecycle management. The "background job" cell: starts, runs, reports progress, and can be stopped gracefully.

## Interface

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

## Built from

Imports, in the TypeScript code: [retry](032-retry.md) (level 1), [timeout](037-timeout.md) (level 1), [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2).

## Used by

No other brick imports it.

## Rules proved

20 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `wRun_keeps`: What holds at the start and is kept by every event holds after any run.
- `worker_never_over_the_limit`: Never more than `limit` tasks run at once, whatever happens.
- `worker_every_task_is_in_one_place`: No task is lost and none is counted twice: after any run, the tasks waiting, running, completed, failed and turned away add up to exactly the tasks submitted.
- `worker_counts_never_exceed_submitted`: So the counts a worker reports never claim more than was asked of it.
- `worker_nothing_begins_unless_running`: A waiting task begins only while the worker is running: not before start, not while it is stopping, not after.
- `worker_first_in_first_begun`: Tasks begin in the order they were submitted: the one that begins is the one at the front.
- `worker_stopped_means_nothing_left`: A stopped worker has nothing running and nothing waiting: stop does not come back early.
- `worker_stop_waits_for_the_last_task`: Stop finishes what is running: a stopping worker becomes stopped exactly when its last running task finishes, however that task ends.
- `worker_restarts_after_stop`: A worker that was stopped can be started again.
- `worker_killed_is_final`: Kill is for good: nothing is left running or waiting, and afterwards no event starts the worker again, runs a task or changes what it completed or failed.
- `worker_stop_always_ends`: A stop always ends: from a worker that is idle or running, after `stop` and the end of each running task, however each ends, the worker is stopped.
- `worker_stop_disturbs_nothing_running`: A stop does not disturb what is running: the count of running tasks and what was completed and failed are as they were, and a task that finishes well while the worker is stopping still counts as completed.
- `worker_killed_means_nothing_left`: A killed worker has nothing running and nothing waiting, like a stopped one.
- `worker_everyone_is_answered_in_the_end`: Everyone is answered in the end: once the worker is stopped or killed, every task that was ever submitted was completed, failed or turned away.
- `worker_a_limit_of_zero_runs_nothing`: A limit of zero runs nothing, ever: no task begins, none completes, none fails.
- `worker_task_attempts`: One task is tried at least once and at most `retries + 1` times.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/worker` |
| Python | `implementations/python/level-3/worker` |
| Go | `implementations/go/level-3/worker` |
| Rust | `implementations/rust/level-3/src/worker.rs` |
| lunna | `implementations/lunna/level-3/worker.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/worker` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/worker_diff.py`, 400 cases.

## Faults found

16 rows in `BUGS.md`: 10 failed the spec as it stood, 6 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 9, 183 to 192, 455, 468 to 469, 787 to 788.

## Spec

`specs/level-3/worker/SPEC.md`, `specs/level-3/worker/SCENARIOS.md`
