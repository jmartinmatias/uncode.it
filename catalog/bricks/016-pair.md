# 016 · pair

Level 0 (Axioms) · family: Values · introduced 2026-03-03

## What it is

The simplest possible container. Two values, together. Everything more complex (lists, maps, trees) can be built from pairs. This is the atom of data structures.

## Interface

```
pair(first, second) → Pair
first(pair) → the first value
second(pair) → the second value
mapPair(fn1, fn2, pair) → pair(fn1(first), fn2(second))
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
| TypeScript | `implementations/typescript/level-0/pair` |
| Python | `implementations/python/level-0/pair` |
| Go | `implementations/go/level-0/pair` |
| Rust | `implementations/rust/level-0/src/pair.rs` |
| lunna | `implementations/lunna/level-0/pair.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/pair` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-0/pair/SPEC.md`, `specs/level-0/pair/SCENARIOS.md`
