# 008 · equals

Level 0 (Axioms) · family: Logic and comparison · introduced 2026-03-03

## What it is

Structural equality comparison. Determines if two values are equivalent.

## Interface

```
equals(a, b) → boolean                       // direct comparison
equalsTo(value) → predicate                  // curried: equalsTo(5)(x) → x === 5
deepEquals(a, b) → boolean                   // recursive structural equality
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

36 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `specEq_is_identity`: The spec's equality is exactly "is the same number".
- `deepEq_iff_eq`: deepEquals is exactly "the same data": nothing more is equal, nothing less.
- `deepEq_agrees_with_equals`: On single values deepEquals is equals: the two must never disagree.
- `deepEq_extra_key`: A value with one more key in front is not deep-equal to the value without it.
- `hash_deterministic`: Asking a hash twice for the same value gives the same answer.
- `hash_respects_equals`: Deep-equal values have equal hashes, for any hash that is a function of the value.
- `cmpInt_consistent`: On ordinary numbers, ordering is consistent: a is below b exactly when b is above a.
- `spec_compare_inconsistent_with_nan`: THE GAP: read literally, the spec breaks its own consistency rule once NaN is in play.
- `the_two_fixes_disagree`: The two fixes disagree on NaN against 0, so the spec has to choose one.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/equals` |
| Python | `implementations/python/level-0/equals` |
| Go | `implementations/go/level-0/equals` |
| Rust | `implementations/rust/level-0/src/equals.rs` |
| lunna | `implementations/lunna/level-0/equals.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/equals` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

1 rows in `BUGS.md`: 0 failed the spec as it stood, 1 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 2.

## Spec

`specs/level-0/equals/SPEC.md`, `specs/level-0/equals/SCENARIOS.md`
