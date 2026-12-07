# 009 · flip

Level 0 (Axioms) · family: Functions · introduced 2026-03-03

## What it is

Reverse the argument order of a two-argument function. Tiny but essential for composability: lets you reuse functions in contexts where the argument order is wrong.

## Interface

```
flip(fn) → function(b, a) → fn(a, b)
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

2 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:


## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/flip` |
| Python | `implementations/python/level-0/flip` |
| Go | `implementations/go/level-0/flip` |
| Rust | `implementations/rust/level-0/src/flip.rs` |
| lunna | `implementations/lunna/level-0/flip.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/flip` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-0/flip/SPEC.md`, `specs/level-0/flip/SCENARIOS.md`
