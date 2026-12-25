# 018 · debounce

Level 1 (Molecules) · family: Time · introduced 2026-03-03

## What it is

Delay execution until input settles. If called again before the delay expires, reset the timer. Only the last call within a burst fires. The "wait for calm" primitive.

## Interface

```
debounce(fn, delayMs) → function(...args) → void

Where:
  fn: (...args) → void
  delayMs: number (milliseconds to wait after last call)
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

17 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `debounce_single_call`: One call fires once, exactly `d` later, with its own argument.
- `debounce_second_call_replaces_first`: A second call inside the waiting time replaces the first: only the second fires, `d` after it.
- `debounce_spaced_calls_both_fire`: Two calls far enough apart both fire, each `d` after its own call.
- `debounce_cancel_fires_nothing`: Cancel before the timer runs out: nothing fires.
- `debounce_flush_fires_now_once`: Flush before the timer runs out: the waiting call fires at once, and only once.
- `debounce_flush_idle`: Flush with nothing waiting does nothing.
- `debounce_leading_single_fires_once`: Leading mode, one call: it fires at once, and not a second time when the timer runs out.
- `debounce_leading_burst`: Leading mode, a burst: the first call fires at once, the last one `d` after it.
- `debounce_leading_flush_ends_burst`: Leading mode: after a flush the burst is over, so the next call fires at once again.
- `debounce_never_fires_more_than_called`: It never fires more often than it was called, whatever the order of calls, cancels and flushes.
- `debounce_fires_only_what_was_called`: It never invents an argument: whatever it fires with was handed to it in some call.
- `debounce_burst_fires_last_only`: A burst of any length fires exactly once: with the last call's argument, `d` after the last call.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/debounce` |
| Python | `implementations/python/level-1/debounce` |
| Go | `implementations/go/level-1/debounce` |
| Rust | `implementations/rust/level-1/src/debounce.rs` |
| lunna | `implementations/lunna/level-1/debounce.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/debounce` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/debounce_diff.py`, 300 cases.

## Faults found

9 rows in `BUGS.md`: 6 failed the spec as it stood, 3 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 46 to 52, 407, 715.

## Spec

`specs/level-1/debounce/SPEC.md`, `specs/level-1/debounce/SCENARIOS.md`
