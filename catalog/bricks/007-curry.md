# 007 · curry

Level 0 (Axioms) · family: Functions · introduced 2026-03-03

## What it is

Transform a multi-argument function into a chain of single-argument functions. The structural version of partial: where partial fixes specific arguments, curry transforms the entire calling convention.

## Interface

```
curry(fn) → curriedFn

Where:
  fn: (a, b, c, ...) → result
  curriedFn: a → b → c → ... → result
  Also accepts multiple args at once: curriedFn(a, b)(c) === curriedFn(a)(b)(c)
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
| TypeScript | `implementations/typescript/level-0/curry` |
| Python | `implementations/python/level-0/curry` |
| Go | `implementations/go/level-0/curry` |
| Rust | `implementations/rust/level-0/src/curry.rs` |
| lunna | `implementations/lunna/level-0/curry.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/curry` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-0/curry/SPEC.md`, `specs/level-0/curry/SCENARIOS.md`
