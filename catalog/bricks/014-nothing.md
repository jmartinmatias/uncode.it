# 014 · nothing

Level 0 (Axioms) · family: Values · introduced 2026-03-03

## What it is

The absence of a value. The zero of data. Every type system needs a way to represent "there is no value here" without crashing.

## Interface

```
nothing                              → the singleton absence value
isNothing(value) → boolean           → true if value is nothing
withDefault(value, fallback) → value or fallback if value is nothing
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

7 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:


## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/nothing` |
| Python | `implementations/python/level-0/nothing` |
| Go | `implementations/go/level-0/nothing` |
| Rust | `implementations/rust/level-0/src/nothing.rs` |
| lunna | `implementations/lunna/level-0/nothing.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/nothing` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-0/nothing/SPEC.md`, `specs/level-0/nothing/SCENARIOS.md`
