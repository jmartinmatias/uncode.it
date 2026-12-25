# scheduler — Task Scheduling

## Core Operations

#### `schedule(task, delayMs) → promise<result>`
Run task after delay.
```
schedule(() => console.log('fired'), 5000) → runs after 5s
```

#### `scheduleRepeating(task, intervalMs) → unsubscribe`
Run task repeatedly.
```
scheduleRepeating(() => tick(), 1000) → runs every 1s, returns unsubscribe()
```

#### `delay(ms) → promise`
Pure delay.
```
await delay(1000)
```

## Holdout Scenarios
1. One-time schedule
2. Repeating schedule
3. Early cancellation
4. Accurate timing
5. Error handling

## Rules proved in Lean, and what the code is held to (24 Nov 2026)
`proofs/lean/Uncode/Level2.lean`, section scheduler: 12 theorems about a model. Time is a number, and a run takes no time. The code in each language is tested against the rules; it is not itself proved.

**One-time (`schedule`).** A one-time schedule is the level 1 `defer` brick under another name, and its four rules are taken from the defer theorems:
- **Not cancelled, the task runs exactly once, exactly at its delay, never earlier.**
- **Cancelled in time, it never runs, and whoever waits is told at once.**
- **A cancel after the task has run changes nothing.**
- **"Cancelled" is reported only when the task did not run.**

**Repeating (`scheduleRepeating`).**
- **Every run is at a whole number of intervals after the start**, never at the start itself, and the runs are evenly spaced: the k-th is at k × interval.
- **Nothing runs at or after the cancel.** Cancelled before the first interval is over, it never runs.
- **The number of runs is one per whole interval that fits before the cancel.** Letting it run longer only adds runs at the end.
- **`immediate` adds exactly one run, at the start**, and changes none of the others.

### The scenarios describe a different brick
This file describes `schedule`, `scheduleRepeating` and `delay`. SCENARIOS.md describes a task queue: `scheduler({ concurrency, rateLimit })` with priorities, pause, resume, drain and clear. All three implementations built what this file describes; the task queue is built in no language.

### Fixed
- **TypeScript: a repeating task started with `immediate` that failed asynchronously ended the program** as an unhandled rejection. Repeating tasks do not throw to the caller, at once or later.
- **Python: `schedule` gave no way to read the result.** A failure was only written to the log. `ScheduledTask.result(timeout)` now gives the value, raises the task's own error, or raises `TaskCancelledException`.
- **Python: a plain function that handed back async work had it thrown away**, never run.
- **Python: a repeating task was timed from the end of the last run**, so a 30 ms task on a 40 ms interval ran every 70 ms. Runs are now planned at start + k × interval.
- **Go: a task that panicked ended the whole program**, and `Await` never returned. The panic is now the task's error; in a repeating task one bad turn is dropped and the later turns go on.

Also fixed on 25 Dec 2026; the Lean definition is run beside the code since then (`scripts/scheduler_diff.py`):
- **Go: a repeating task could begin one more turn after `Stop`** when a tick had waited behind a slow turn, and a task with a delay of 0 ran although it was cancelled at once.
- **Go: the delay counted from the moment the goroutine ran**, not from the call.
- **Python: a task that ended with CancelledError or SystemExit gave None** as its result, and ended a repeating task. It is the task's own error now, and the later turns go on.
- **Python, class `Scheduler`: async work handed back by a plain function was never run, `cancel` said yes for a task that was already running, and `cancel_all` could stop half way** when a task ended meanwhile.

### Choices made where this spec was silent
- **TypeScript: a cancel that arrives while the task is running changes nothing.** Before, the waiter was told "cancelled" although the task ran to the end.
- **TypeScript: a delay or interval longer than one timer can hold (about 24.8 days) is waited in full.** Before, a 30-day repeating task ran over a hundred times in the first fraction of a second.
- **Go: an interval of zero or less counts as 1 ms.** Before, it panicked.
- **Go: a delay or interval beyond what the clock holds (292 years) counts as that.** Before, it was over at once.
- An interval below 1 ms (TypeScript) counts as 1 ms.
- **Python's `Scheduler` class: an ID names one task.** A task given an ID that is in use takes its place, and the earlier one is cancelled. Before, the second task never ran.
- **Python's `CronScheduler`: a job that fails waits for its next turn**, like one that succeeds. Before, it ran again every 0.1 s.

### Still different between languages, not changed
- **A run that is slower than its interval:** TypeScript starts the next run on time, so runs can overlap; Python and Go wait for the run to end and then catch up, skipping the turns it missed.
- **Python's `schedule` refuses a negative delay with an error; TypeScript and Go treat it as 0.**
- **Python and Go have no `immediate` option.**

Rust and lunna hold the models. In Rust the one-time schedule is the level 1 `defer` module, re-exported, as in the proofs.
