# 092 · signature

Level 1 (Molecules) · family: Audit trail · introduced 2026-11-22

## What it is

Prove who stands behind a value. The holder of a secret key signs; anyone with the matching public key can check the signature, and nobody without the secret key can make one.

## Interface

```
public_key(secret)                → public            (both as hex text: 64 characters)
sign(value, secret)               → signature         (hex text, 128 characters; error on a bad secret)
verify(value, signature, public)  → boolean           (never an error)

Where:
  the algorithm is Ed25519 (RFC 8032)
  what is signed is the level 0 hash of the value, as its 64 ASCII characters
  hex is lowercase
```

## Built from

Imports, in the TypeScript code: [hash](090-hash.md) (level 0).

## Used by

[gate](094-gate.md) (level 3), [keeper](095-keeper.md) (level 4), [kept-machine](096-kept-machine.md) (level 5), [toolbox](097-toolbox.md) (level 5).

## Rules proved

No section of the Lean library carries this brick's name. Either it has no proved rule or its rules sit in a section named for another brick: search `proofs/lean/LIBRARY.md`.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/signature` |
| Python | `implementations/python/level-1/signature` |
| Go | `implementations/go/level-1/signature` |
| Rust | `implementations/rust/level-1/src/signature.rs` |
| lunna | `implementations/lunna/level-1/signature.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/signature` |

Compared between Python, TypeScript, Go, Rust and lunna on random cases, not with a Lean definition: `scripts/signature_diff.py`, 600 cases.

## Faults found

3 rows in `BUGS.md`: 2 failed the spec as it stood, 0 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 459, 693, 699.

## Limits and open points

**What it does not do**

- **The hand-written implementations are not constant time.** Checking a signature uses only
  public data, so that is safe. Signing with them can leak the key to someone who can time the
  machine: for a key that matters, sign with a vetted library (Node's and Go's here are).
- **It does not say whose key it is.** A public key is 64 characters. Tying it to "ana" is a
  decision made where keys are declared (a gate rule, a nolo file), and that place must be protected.
- **It does not keep the secret safe.** A stolen secret key signs as its owner. There is no
  revocation or expiry here.
- **No proof in Lean.** That Ed25519 cannot be forged is a cryptographic assumption, not a theorem
  that can be checked here. What is checked is that every implementation computes the same function.

- Still open: Signature (row 693): the TypeScript check answers as the OpenSSL inside Node answers, so on another Node it can refuse a signature the other four languages accept (seen: a signature whose first half is the identity point). The fix is a check that decides this case itself, in TypeScript; not built. CI pins Node 22 meanwhile. The suite has run on two machines only: this one and GitHub's runner.

## Spec

`specs/level-1/signature/SPEC.md`, `specs/level-1/signature/SCENARIOS.md`
