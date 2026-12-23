# 011 · is-type

Level 0 (Axioms) · family: Logic and comparison · introduced 2026-03-03

## What it is

Type inspection. Determine what kind of value something is. The primitive that enables runtime dispatch and validation.

## Interface

```
isType(value) → string                    // returns type name
isNumber(value) → boolean
isString(value) → boolean  
isBool(value) → boolean
isFunction(value) → boolean
isList(value) → boolean
isPair(value) → boolean
isNothingType(value) → boolean            // alias for isNothing, but in the type family
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

6 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `isType_names`: Each kind of value gets its own name, as the spec lists them.
- `isNothingType_only_nothing`: isNothingType is true of nothing, and of nothing else.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/is-type` |
| Python | `implementations/python/level-0/is_type` |
| Go | `implementations/go/level-0/is-type` |
| Rust | `implementations/rust/level-0/src/is_type.rs` |
| lunna | `implementations/lunna/level-0/is_type.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/is-type` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

1 rows in `BUGS.md`: 0 failed the spec as it stood, 0 were choices where the spec was silent, 1 were missing parts, 0 were wrong statements in the spec. Rows 674.

## Spec

`specs/level-0/is-type/SPEC.md`, `specs/level-0/is-type/SCENARIOS.md`
