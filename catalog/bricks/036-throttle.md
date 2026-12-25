# 036 · throttle

Level 1 (Molecules) · family: Time · introduced 2026-03-03

## What it is

Limit execution frequency. Guarantees fn runs at most once per interval, no matter how often called. The "rate limiter" primitive.

## Interface

```
throttle(fn, intervalMs) → function(...args) → void

Where:
  fn: (...args) → void
  intervalMs: number (minimum time between executions)
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

18 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `throttle_first_call_fires_at_once`: The first call fires at once.
- `throttle_call_in_window_ignored`: A call inside the window is ignored (without `trailing`).
- `throttle_call_after_window_fires`: A call after the window fires at once, like a first call.
- `throttle_zero_interval_every_call_fires`: An interval of zero, with `leading` on: three calls in time order all fire, each at its own time.
- `throttle_trailing_fires_last_at_window_end`: With `leading` and `trailing` on: the first call fires at once and opens the window; of two more calls inside the window, only the last fires, when the window ends.
- `throttle_cancel_drops_the_waiting_call`: Cancel drops the waiting call: nothing fires when the window ends.
- `throttle_cancel_keeps_the_window`: Cancel does not reopen the gate: a call still inside the window stays ignored.
- `throttle_trailing_only`: Leading off, trailing on: the first call does not fire at once; the last of the window fires at its end.
- `throttle_firings_at_least_an_interval_apart`: The point of throttle: for events given in time order, in whatever mode, two firings are never closer than `d`.
- `throttle_never_fires_more_than_called`: It never fires more often than it was called.
- `throttle_fires_only_what_was_called`: It never invents an argument: whatever it fires with was handed to it in some call.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/throttle` |
| Python | `implementations/python/level-1/throttle` |
| Go | `implementations/go/level-1/throttle` |
| Rust | `implementations/rust/level-1/src/throttle.rs` |
| lunna | `implementations/lunna/level-1/throttle.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/throttle` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/throttle_diff.py`, 300 cases.

## Faults found

15 rows in `BUGS.md`: 8 failed the spec as it stood, 6 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 53 to 60, 148, 407, 702, 710, 715, 791 to 792.

## Spec

`specs/level-1/throttle/SPEC.md`, `specs/level-1/throttle/SCENARIOS.md`
