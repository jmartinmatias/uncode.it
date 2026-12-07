# 002 · apply

Level 0 (Axioms) · family: Functions · introduced 2026-03-03

## What it is

Function application. The most fundamental operation: give a value to a function. Everything else is sugar on top of apply.

## Interface

```
apply(fn, value) → fn(value)
applyTo(value) → function(fn) → fn(value)     // flipped: value first, then function
applyAll(fn, values) → fn(v1, v2, ..., vN)    // spread application
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

4 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:


## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/apply` |
| Python | `implementations/python/level-0/apply` |
| Go | `implementations/go/level-0/apply` |
| Rust | `implementations/rust/level-0/src/apply.rs` |
| lunna | `implementations/lunna/level-0/apply.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/apply` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-0/apply/SPEC.md`, `specs/level-0/apply/SCENARIOS.md`
