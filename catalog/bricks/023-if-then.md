# 023 · if-then

Level 1 (Molecules) · family: Control flow · introduced 2026-03-03

## What it is

A composable conditional execution primitive. Takes a predicate and two branches (then/else). Returns the result of the executed branch.

## Interface

```
ifThen(predicate, thenBranch, elseBranch?) → function(input) → result

Where:
  predicate:    input → boolean
  thenBranch:   input → result
  elseBranch:   input → result  (optional)
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

13 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `ifThen_passes`: When the test passes, the then-branch decides, whatever the else-branch is.
- `ifThen_fails`: When the test fails, the else-branch decides, whatever the then-branch is.
- `ifThen_same_branches`: The same thing on both branches makes the test irrelevant.
- `ifThen_negated_swaps`: Turning the test round swaps the branches.
- `ifThen_same_test_nested`: Asking the same question again inside a branch adds nothing.
- `ifThenOnly_result`: Without an else: a result when the test passes, nothing when it fails.
- `ifThenOnly_with_default`: Filling in the missing else gives the full form.
- `ifThen_is_select`: if-then is a select of one case, with the else as its default.
- `ifThen_chain_is_select`: A chain of if, else-if, else is a select of two cases with a default.
- `map_after_ifThen`: A step applied after the choice is the same as applying it on both branches.
- `ifThen_with_not_swaps_the_branches`: Built from level 0: turning the test round with `not` swaps the two branches.
- `ifThen_with_and_is_two_tests`: Built from level 0: a test made with `and` is two tests, one inside the other.
- `ifThen_with_or_is_two_tests`: Built from level 0: a test made with `or` is two tests, one after the other.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/if-then` |
| Python | `implementations/python/level-1/if-then` |
| Go | `implementations/go/level-1/if-then` |
| Rust | `implementations/rust/level-1/src/if_then.rs` |
| lunna | `implementations/lunna/level-1/if_then.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/if-then` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

1 rows in `BUGS.md`: 1 failed the spec as it stood, 0 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 38.

## Spec

`specs/level-1/if-then/SPEC.md`, `specs/level-1/if-then/SCENARIOS.md`
