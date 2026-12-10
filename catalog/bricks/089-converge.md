# 089 · converge

Level 0 (Axioms) · family: Functions · introduced 2026-11-22

## What it is

Give one input to two functions and combine their answers. With identity and constant, it is the third of the three combinators (I, K, S) that every other function can be built from. Added 22 Nov 2026: level 0 had I (identity) and K (constant) but not S.

## Interface

```
converge(combine, f, g) → function(x) → combine(f(x), g(x))
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

6 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `S_is_converge_with_identity`: S is converge with identity as its first branch.
- `converge_pair_fork`: converge into a pair applies two functions to one input and pairs the results.
- `converge_compose`: converge after compose: preparing the input first is the same as preparing it in each branch.
- `SKK_is_identity`: S, K and nothing else rebuild identity: S K K = I, for any second branch.
- `SK_builds_compose`: With K and S (constant and converge), composition can be built: S (K f) g = f ∘ g.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/converge` |
| Python | `implementations/python/level-0/converge` |
| Go | `implementations/go/level-0/converge` |
| Rust | `implementations/rust/level-0/src/converge.rs` |
| lunna | `implementations/lunna/level-0/converge.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/converge` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

No row of `BUGS.md` names this brick.

## Spec

`specs/level-0/converge/SPEC.md`, `specs/level-0/converge/SCENARIOS.md`
