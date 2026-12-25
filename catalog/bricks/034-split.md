# 034 · split

Level 1 (Molecules) · family: Collections · introduced 2026-03-03

## What it is

Fan-out: send one input to multiple functions in parallel. Each function receives the same input independently. The "broadcast" primitive.

## Interface

```
split(fn1, fn2, ..., fnN) → function(input) → [result1, result2, ..., resultN]

Where:
  fn1: A → B
  fn2: A → C
  ...
  result: tuple of all results, ordered by function position
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

10 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `split_one_result_each`: One result per function.
- `split_results_in_function_order`: The result at a position is that function's own, for the same input as every other.
- `split_none_and_one`: No functions give no results; one function gives its one result.
- `split_joins`: Two lists of functions, one after the other, give the two lists of results, one after the other.
- `map_after_split`: A function applied to every result is the same as chaining it onto every function.
- `splitE_all_succeed`: When every function succeeds, the results come out, in order.
- `splitE_first_failure_wins`: If the functions before one all succeed and it fails, its error comes out, whatever the functions after it would do.
- `splitE_succeeds_iff`: It succeeds exactly when every function does.
- `splitE_one_result_each`: A success has one result per function.
- `split_of_two_is_converge`: Built from level 0: a split into two functions is `converge` with "put both in a list".

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/split` |
| Python | `implementations/python/level-1/split` |
| Go | `implementations/go/level-1/split` |
| Rust | `implementations/rust/level-1/src/split.rs` |
| lunna | `implementations/lunna/level-1/split.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/split` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

4 rows in `BUGS.md`: 3 failed the spec as it stood, 1 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 29 to 31, 716.

## Spec

`specs/level-1/split/SPEC.md`, `specs/level-1/split/SCENARIOS.md`
