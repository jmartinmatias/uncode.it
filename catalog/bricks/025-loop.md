# 025 · loop

Level 1 (Molecules) · family: Control flow · introduced 2026-03-03

## What it is

Composable iteration primitives. Functional wrappers for transform, filter, accumulate, and iterate-until patterns.

## Interface

```
mapOver(fn)       → function(items) → transformed items
filterBy(pred)    → function(items) → filtered items
reduceInto(reducer, initial) → function(items) → accumulated value
iterateUntil(step, done, maxIter?) → function(initial) → final state

Where:
  fn:       (item, index) → new_item
  pred:     (item, index) → boolean
  reducer:  (accumulator, item, index) → new_accumulator
  step:     state → new_state
  done:     state → boolean
  maxIter:  integer (safety limit, default 10000)
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

9 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `iterate_steps_within_limit`: It never takes more steps than the limit.
- `iterate_result_is_the_step_repeated`: The final state is the starting state with the step applied exactly that many times.
- `iterate_flag_is_honest`: The flag says exactly whether the condition holds for the final state.
- `iterate_gave_up_only_at_the_limit`: If it did not finish, it used every step it was allowed: it was the limit that stopped it.
- `iterate_stops_at_the_first_done`: It never steps past a state where the condition holds: no state before the last one had it.
- `iterate_already_done`: A state where the condition already holds is returned as it is, with no step taken.
- `iterate_limit_zero`: A limit of zero takes no step.
- `iterate_larger_limit_same_answer`: Once it has finished within a limit, a larger limit changes nothing.
- `stepN_is_composeAll_of_the_step_repeated`: Built from level 0: taking a step `n` times is `composeAll` of the step repeated `n` times.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/loop` |
| Python | `implementations/python/level-1/loop` |
| Go | `implementations/go/level-1/loop` |
| Rust | `implementations/rust/level-1/src/loop.rs` |
| lunna | `implementations/lunna/level-1/loop.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/loop` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

4 rows in `BUGS.md`: 2 failed the spec as it stood, 2 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 42 to 45.

## Spec

`specs/level-1/loop/SPEC.md`, `specs/level-1/loop/SCENARIOS.md`
