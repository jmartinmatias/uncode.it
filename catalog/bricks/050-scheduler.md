# 050 · scheduler

Level 2 (Compounds) · family: Time · introduced 2026-03-03

## What it is

(the spec gives no purpose)

## Interface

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

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

12 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `schedule_runs_once_at_the_delay`: Not cancelled: the task runs exactly once, exactly `delay` after it was scheduled.
- `schedule_cancelled_in_time_never_runs`: Cancelled in time: the task never runs, and whoever waits is told at once.
- `schedule_late_cancel_changes_nothing`: A cancel after the task has run changes nothing: the result stands.
- `schedule_cancelled_only_if_it_did_not_run`: "Cancelled" is reported only when the task did not run.
- `repeating_never_runs_after_the_cancel`: Nothing runs at or after the cancel.
- `repeating_runs_on_the_interval`: Every run is at a whole number of intervals after the start, and never at the start itself.
- `repeating_number_of_runs`: How many runs there are: one per whole interval that fits before the cancel.
- `repeating_runs_are_evenly_spaced`: The runs are evenly spaced: the k-th one (counting from 0) is at `(k + 1) * interval`.
- `repeating_cancelled_early_never_runs`: Cancelled before the first interval is over: it never runs.
- `repeating_longer_only_adds_runs`: Letting it run longer only adds runs at the end: the earlier ones are the same.
- `repeating_immediate_adds_one_run_at_the_start`: `immediate` adds exactly one run, at the start, and changes none of the others.
- `repeating_immediate_cancelled_at_once_never_runs`: Cancelled in the same instant it was started, even an `immediate` task never runs.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/scheduler` |
| Python | `implementations/python/level-2/scheduler` |
| Go | `implementations/go/level-2/scheduler` |
| Rust | `implementations/rust/level-2/src/scheduler.rs` |
| lunna | `implementations/lunna/level-2/scheduler.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/scheduler` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/scheduler_diff.py`, 300 cases.

## Faults found

16 rows in `BUGS.md`: 12 failed the spec as it stood, 3 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 99 to 107, 409, 713, 715, 718, 794 to 796.

## Spec

`specs/level-2/scheduler/SPEC.md`, `specs/level-2/scheduler/SCENARIOS.md`
