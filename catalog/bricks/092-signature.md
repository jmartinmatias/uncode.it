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

[gate](094-gate.md) (level 3), [keeper](095-keeper.md) (level 4).

A change here reaches 4 bricks in all. Beyond the ones above, through them: [kept-machine](096-kept-machine.md) (level 5), [toolbox](097-toolbox.md) (level 5).

## Rules proved

5 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `gate_approvers_are_in_the_events`: Every approver of a request that started with none appears in the events as an approval: the gate invents no approver.
- `gate_every_approver_signed`: Every approver of a request the log was accepted for really signed their approval.
- `gate_done_was_approved_and_signed`: The trust column with signatures: a signed log that replays to "done" under a rule asking for `need` approvals shows at least `need` different people, none the requester, each permitted, and each of them signed their own approval.
- `gate_a_wrong_signature_spoils_the_log`: A signature made by someone else does not count: if the key under which an approval checks out is not the named approver's, the log is not well signed for that entry, whatever else is in it.
- `gate_on_a_record_log`: In a log kept by the record brick nothing is dated after its newest entry; and when the gate, replaying that log oldest first, shows the action as done, the approvals were there.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/signature` |
| Python | `implementations/python/level-1/signature` |
| Go | `implementations/go/level-1/signature` |
| Rust | `implementations/rust/level-1/src/signature.rs` |
| lunna | `implementations/lunna/level-1/signature.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/signature` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/signature_diff.py`, 600 cases.

## Faults found

2 rows in `BUGS.md`: 2 failed the spec as it stood, 0 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 459, 693.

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
