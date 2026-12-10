# 004 · compare

Level 0 (Axioms) · family: Logic and comparison · introduced 2026-03-03

## What it is

Ordering comparison. Determines the relative order of two values.

## Interface

```
compare(a, b) → -1 | 0 | 1                   // a < b → -1, a = b → 0, a > b → 1
compareBy(fn) → comparator                     // compare by derived value: compareBy(x → x.age)
reverseCompare(comparator) → comparator        // flip ordering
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
| TypeScript | `implementations/typescript/level-0/compare` |
| Python | `implementations/python/level-0/compare` |
| Go | `implementations/go/level-0/compare` |
| Rust | `implementations/rust/level-0/src/compare.rs` |
| lunna | `implementations/lunna/level-0/compare.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/compare` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

2 rows in `BUGS.md`: 0 failed the spec as it stood, 2 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 1, 5.

## Spec

`specs/level-0/compare/SPEC.md`, `specs/level-0/compare/SCENARIOS.md`
