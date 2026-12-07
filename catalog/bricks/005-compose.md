# 005 · compose

Level 0 (Axioms) · family: Functions · introduced 2026-03-03

## What it is

Function composition. The most fundamental combinator. Takes two functions and returns a new function that applies them in sequence. Everything else is built from this.

## Interface

```
compose(f, g) → function(x) → g(f(x))        // left-to-right (f first, then g)
composeRight(f, g) → function(x) → f(g(x))   // right-to-left (mathematical convention)
composeAll(...fns) → function(x) → result     // N-ary left-to-right composition
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

8 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:


## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/compose` |
| Python | `implementations/python/level-0/compose` |
| Go | `implementations/go/level-0/compose` |
| Rust | `implementations/rust/level-0/src/compose.rs` |
| lunna | `implementations/lunna/level-0/compose.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/compose` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-0/compose/SPEC.md`, `specs/level-0/compose/SCENARIOS.md`
