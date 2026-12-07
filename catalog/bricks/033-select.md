# 033 · select

Level 1 (Molecules) · family: Control flow · introduced 2026-03-03

## What it is

Pattern matching primitive. Maps an input to one of N branches based on matching conditions. The functional equivalent of switch/case but composable and type-safe.

## Interface

```
select(cases, defaultCase?) → function(input) → result

Where:
  cases:        list of { when: input → boolean, then: input → result }
  defaultCase:  input → result  (optional)
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

11 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `select_no_cases`: With no cases, the default decides; with no default either, there is no answer.
- `select_first_case_matches`: A first case that matches decides, whatever comes after it: the later cases and the default do not matter, and only one test is looked at.
- `select_first_case_skipped`: A first case that does not match is skipped.
- `select_first_match_wins`: The general statement: if nothing before a case matches and it does, it decides.
- `select_nothing_matches`: If no case matches, the default decides; with no default there is no answer.
- `select_with_default_always_answers`: With a default there is always an answer.
- `select_joins`: Two lists of cases, one after the other: the first list decides if it can, otherwise the second.
- `select_tests_run_bounds`: The tests are looked at one by one until the first match: never more than there are cases.
- `select_catch_all_hides_default`: A case whose test always passes catches everything after it: the default is never reached.
- `select_one_case_is_if_then_else`: One case and a default is "if the test passes then this, otherwise that".
- `select_constant_true_is_a_catch_all`: Built from level 0: a case whose test is `constant true` always decides: it is a catch-all.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/select` |
| Python | `implementations/python/level-1/select-pattern` |
| Go | `implementations/go/level-1/select` |
| Rust | `implementations/rust/level-1/src/select.rs` |
| lunna | `implementations/lunna/level-1/select.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/select` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

1 rows in `BUGS.md`: 1 failed the spec as it stood, 0 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 28.

## Spec

`specs/level-1/select/SPEC.md`, `specs/level-1/select/SCENARIOS.md`
