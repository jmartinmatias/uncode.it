# 037 · timeout

Level 1 (Molecules) · family: Failure handling · introduced 2026-03-03

## What it is

Bounded execution primitive. Wraps an async operation with a time limit. If the operation doesn't complete within the limit, it fails.

## Interface

```
timeout(operation, ms, options?) → result (or throws TimeoutError)

Where:
  operation:   (stop) → result (async/concurrent); stop is how it is told to stop, below
  ms:          integer (milliseconds)
  options:
    onTimeout: () → void (cleanup callback)
    message:   string (custom error message)
```

## Built from

Imports no other brick.

## Used by

[fetcher](042-fetcher.md) (level 2), [api-client](054-api-client.md) (level 3), [pipeline](058-pipeline.md) (level 3), [worker](063-worker.md) (level 3).

A change here reaches 6 bricks in all. Beyond the ones above, through them: [data-pipeline](067-data-pipeline.md) (level 4), [web-service](073-web-service.md) (level 5).

## Rules proved

15 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `timeout_nonpositive`: A limit of zero or less fails at once, whatever the work would have done...
- `timeout_nonpositive_not_started`: ...and the work is not even started.
- `timeout_in_time_value`: Work that finishes in time: the caller gets its result, unchanged.
- `timeout_in_time_own_error`: Work that fails in time: the caller gets the work's own error, unchanged.
- `timeout_late`: Work that would finish too late: the caller gets a timeout, and the late result is dropped.
- `timeout_never`: Work that never finishes: the caller still gets an answer.
- `timeout_value_sound`: A value is never invented: if the caller got `a`, the work really produced `a`, in time.
- `timeout_failure_sound`: An error is never invented either: a reported failure is the work's own, in time.
- `timeout_timedOut_iff`: So a timeout is reported exactly when the limit is not positive, the work never finishes, or it finishes too late.
- `timeout_told_iff`: **At the limit the work is told to stop**: it is told exactly when it was started and the caller got a timeout.
- `timeout_wider_keeps_answer`: A wider limit never takes an answer away: what came back in time under `ms` comes back the same under any larger limit.
- `settle_first_wins`: One outcome: the first arrival wins, whatever arrives afterwards and however often.
- `settle_some_of_nonempty`: Never neither: as soon as anything has arrived, there is an outcome.
- `settle_late_arrivals_ignored`: Never both: more arrivals after the outcome leave it as it was.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/timeout` |
| Python | `implementations/python/level-1/timeout` |
| Go | `implementations/go/level-1/timeout` |
| Rust | `implementations/rust/level-1/src/timeout.rs` |
| lunna | `implementations/lunna/level-1/timeout.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/timeout` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/timeout_diff.py`, 300 cases.

## Faults found

17 rows in `BUGS.md`: 15 failed the spec as it stood, 1 were choices where the spec was silent, 1 were missing parts, 0 were wrong statements in the spec. Rows 6 to 8, 407, 410, 711, 715 to 716, 785 to 790, 835 to 836, 846.

## Spec

`specs/level-1/timeout/SPEC.md`, `specs/level-1/timeout/SCENARIOS.md`
