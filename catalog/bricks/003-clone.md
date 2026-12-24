# 003 · clone

Level 0 (Axioms) · family: Values · introduced 2026-03-03

## What it is

Create an independent deep copy of a value. The "isolation" primitive: ensures downstream mutations cannot affect the original. Without clone, composition with impure functions is unsafe.

## Interface

```
clone(value) → deepCopy

Where:
  value: any
  deepCopy: structurally identical but referentially independent
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

1 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:


## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/clone` |
| Python | `implementations/python/level-0/clone` |
| Go | `implementations/go/level-0/clone` |
| Rust | `implementations/rust/level-0/src/clone.rs` |
| lunna | `implementations/lunna/level-0/clone.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/clone` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

3 rows in `BUGS.md`: 3 failed the spec as it stood, 0 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 696 to 698.

## Spec

`specs/level-0/clone/SPEC.md`, `specs/level-0/clone/SCENARIOS.md`
