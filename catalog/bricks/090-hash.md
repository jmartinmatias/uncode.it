# 090 · hash

Level 0 (Axioms) · family: Audit trail · introduced 2026-11-22

## What it is

A fingerprint of a value: a short text that is the same for equal values, the same in every language, and different for different values in practice. Added 22 Nov 2026 as the base of the governance column: a log entry is sealed by the hash of the entry before it.

## Interface

```
hash(value) → text of 64 lowercase hex characters     // SHA-256 of canonical(value)
canonical(value) → bytes                               // the encoding the hash is taken over
```

## Built from

Imports no other brick.

## Used by

[chain](091-chain.md) (level 1), [signature](092-signature.md) (level 1), [record](093-record.md) (level 2), [keeper](095-keeper.md) (level 4), [kept-machine](096-kept-machine.md) (level 5), [toolbox](097-toolbox.md) (level 5).

A change here reaches 7 bricks in all. Beyond the ones above, through them: [gate](094-gate.md) (level 3).

## Rules proved

2 theorems in `proofs/lean/Uncode/Level0.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `hash_deterministic`: A hash is a function of the value and nothing else (no clock, no randomness, no address), so asking twice gives the same answer.
- `hash_respects_equals`: Equal values have equal hashes, for any hash that is a function of the value: 1 and 1.0, NaN and NaN, and an object with its keys in another order hash alike.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-0/hash` |
| Python | `implementations/python/level-0/hash` |
| Go | `implementations/go/level-0/hash` |
| Rust | `implementations/rust/level-0/src/hash.rs` |
| lunna | `implementations/lunna/level-0/hash.lunna` |
| Reasoning pattern | `implementations/reasoning/level-0/hash` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/hash_diff.py`, 3000 cases.

## Faults found

7 rows in `BUGS.md`: 3 failed the spec as it stood, 2 were choices where the spec was silent, 2 were missing parts, 0 were wrong statements in the spec. Rows 482 to 483, 490, 657 to 659, 667.

## Spec

`specs/level-0/hash/SPEC.md`, `specs/level-0/hash/SCENARIOS.md`
