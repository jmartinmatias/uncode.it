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
- `deepEq_extra_key`: An object with an extra key is not equal, whichever side it is on.
- `hash_deterministic`: A hash is a function of the value and nothing else (no clock, no randomness, no address), so asking twice gives the same answer.
- `hash_respects_equals`: Equal values have equal hashes, for any hash that is a function of the value: 1 and 1.0, NaN and NaN, and an object with its keys in another order hash alike.
- `cmpInt_consistent`: On ordinary numbers, ordering is consistent and transitive.
- `spec_compare_inconsistent_with_nan`: THE GAP: read literally, the spec breaks its own consistency rule once NaN is in play.
- `the_two_fixes_disagree`: Both fixes are sound, and they disagree: so the spec has to choose one.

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
