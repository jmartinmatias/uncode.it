# 022 · guard

Level 1 (Molecules) · family: Control flow · introduced 2026-03-03

## What it is

Precondition validation primitive. Validates input against a set of conditions before allowing execution. The gatekeeper pattern.

## Interface

```
guard(conditions) → function(input) → result

Where:
  conditions:  list of { check: input → boolean, message: string }
  result:      { ok: true, value: input } or { ok: false, errors: list of string }
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

10 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `guard_passes_iff`: It passes exactly when every condition passes.
- `guard_returns_the_value`: When it passes, the value comes back untouched.
- `guard_no_conditions`: No conditions: everything passes.
- `guard_reports_every_failure`: Every failing condition is reported: one message per failure, none left out.
- `guard_messages_bounded`: Never more messages than conditions.
- `guard_message_iff`: A message is reported exactly when it belongs to a condition that fails.
- `guard_joins`: Two lists of conditions, one after the other: the messages of the first, then of the second.
- `guard_both_iff_combined`: Passing two guards is the same as passing one guard with all the conditions.
- `guard_again`: Guarding a value that already passed, again, changes nothing.
- `guard_passes_iff_andAll`: Built from level 0: a guard has nothing to report exactly when the level 0 `andAll` of its conditions holds.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/guard` |
| Python | `implementations/python/level-1/guard` |
| Go | `implementations/go/level-1/guard` |
| Rust | `implementations/rust/level-1/src/guard.rs` |
| lunna | `implementations/lunna/level-1/guard.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/guard` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

3 rows in `BUGS.md`: 3 failed the spec as it stood, 0 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 39 to 41.

## Spec

`specs/level-1/guard/SPEC.md`, `specs/level-1/guard/SCENARIOS.md`
