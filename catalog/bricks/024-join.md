# 024 · join

Level 1 (Molecules) · family: Collections · introduced 2026-03-03

## What it is

Fan-in: combine multiple values (typically from a split) into one result using a joiner function. The "merge point" primitive. Inverse of split.

## Interface

```
join(joiner) → function(values: [A, B, ...]) → result

Where:
  joiner: (a: A, b: B, ...) → C
  values: array/tuple of inputs (typically from split)
  result: C
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

7 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `join_after_split`: After a split, the joiner sees each function's result, in the order of the functions.
- `join_after_split_two`: With two functions: the joiner gets the first one's result, then the second one's.
- `join_identity_after_split`: Joining with "give me the list back" undoes nothing and loses nothing: split, then that join, is split.
- `join_sees_one_value_per_function`: The joiner is handed exactly as many values as there were functions.
- `reduce_is_a_join`: A reduce is a join: combining the values one by one is one way of joining them.
- `join_not_reached_after_a_failed_split`: When the split before it fails, the joiner is never consulted: the failure passes through.
- `join_is_apply`: Built from level 0: a join is `apply`: the joiner called with the values.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/join` |
| Python | `implementations/python/level-1/join` |
| Go | `implementations/go/level-1/join` |
| Rust | `implementations/rust/level-1/src/join.rs` |
| lunna | `implementations/lunna/level-1/join.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/join` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

2 rows in `BUGS.md`: 0 failed the spec as it stood, 2 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 36 to 37.

## Spec

`specs/level-1/join/SPEC.md`, `specs/level-1/join/SCENARIOS.md`
