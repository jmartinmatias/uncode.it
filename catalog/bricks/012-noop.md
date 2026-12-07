# 012 · noop

Level 0 (Axioms) · family: Functions · introduced 2026-03-03

## What it is

The "do nothing" function. The identity element for side effects. Where identity preserves a value, noop preserves absence: it accepts anything and returns nothing.

## Interface

```
noop(...args) → undefined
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
| TypeScript | `implementations/typescript/level-0/noop` |
| Python | `implementations/python/level-0/noop` |
| Go | `implementations/go/level-0/noop` |
| Rust | `implementations/rust/level-0/src/noop.rs` |
| lunna | `implementations/lunna/level-0/noop.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/noop` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-0/noop/SPEC.md`, `specs/level-0/noop/SCENARIOS.md`
