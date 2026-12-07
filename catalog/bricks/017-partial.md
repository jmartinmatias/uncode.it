# 017 · partial

Level 0 (Axioms) · family: Functions · introduced 2026-03-03

## What it is

Partial application. Fix some arguments of a function, return a new function that takes the rest. The mechanism that makes all curried APIs possible.

## Interface

```
partial(fn, ...fixedArgs) → function(...remainingArgs) → result
curry(fn) → auto-curried version of fn
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

6 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:


## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/partial` |
| Python | `implementations/python/level-0/partial` |
| Go | `implementations/go/level-0/partial` |
| Rust | `implementations/rust/level-0/src/partial.rs` |
| lunna | `implementations/lunna/level-0/partial.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/partial` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-0/partial/SPEC.md`, `specs/level-0/partial/SCENARIOS.md`
