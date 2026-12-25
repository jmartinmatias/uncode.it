# 019 · defer

Level 1 (Molecules) · family: Time · introduced 2026-03-03

## What it is

Schedule a function for later execution. The "do this next" primitive: defers work to the next tick, a specific delay, or an idle period.

## Interface

```
defer(fn, delayMs?) → { promise, cancel }

Where:
  fn: () → A
  delayMs: number (optional, default 0: next tick)
  promise: Promise<A> (resolves with fn's return value)
  cancel: () → void (prevents execution if not yet run)
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

10 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `defer_runs_once_at_the_delay`: Not cancelled: the work runs exactly once, exactly `d` after the call, never earlier.
- `defer_gives_the_value`: The promise gives the work's own value.
- `defer_gives_the_error_unchanged`: The work's own error comes out unchanged.
- `defer_cancel_in_time`: Cancelled in time: the work never runs, and the promise settles at once, at the cancel.
- `defer_cancel_too_late_changes_nothing`: A cancel after the work has run changes nothing.
- `defer_zero_delay_can_still_be_cancelled`: A delay of zero is still later: a cancel at the very instant of the call prevents the work.
- `defer_runs_at_most_once`: The work runs at most once, whatever is cancelled and when.
- `defer_did_not_run_iff_cancelled_in_time`: The work did not run exactly when some cancel came in time.
- `defer_cancelled_means_it_did_not_run`: The outcome says "cancelled" only when the work did not run: a cancel never hides a result.
- `defer_cancel_again_changes_nothing`: Cancelling again changes nothing: once a cancel has taken effect, later ones are ignored.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/defer` |
| Python | `implementations/python/level-1/defer` |
| Go | `implementations/go/level-1/defer` |
| Rust | `implementations/rust/level-1/src/defer.rs` |
| lunna | `implementations/lunna/level-1/defer.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/defer` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/defer_diff.py`, 300 cases.

## Faults found

12 rows in `BUGS.md`: 8 failed the spec as it stood, 4 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 61 to 67, 407, 712 to 713, 802 to 803.

## Spec

`specs/level-1/defer/SPEC.md`, `specs/level-1/defer/SCENARIOS.md`
