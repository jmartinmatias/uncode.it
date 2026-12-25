# SPEC: signature

## Purpose
Prove who stands behind a value. The holder of a secret key signs; anyone with the matching
public key can check the signature, and nobody without the secret key can make one.

## Interface (pseudocode)
```
public_key(secret)                → public            (both as hex text: 64 characters)
sign(value, secret)               → signature         (hex text, 128 characters; error on a bad secret)
verify(value, signature, public)  → boolean           (never an error)

Where:
  the algorithm is Ed25519 (RFC 8032)
  what is signed is the level 0 hash of the value, as its 64 ASCII characters
  hex is lowercase
```

## Behavior
- `verify(value, sign(value, secret), public_key(secret))` is true.
- A signature made over one value does not verify for a different value, compared by content as
  level 0 hash does: `1` for `1.0` or keys in another order is the same value.
- A signature does not verify under another public key.
- Change any character of a signature and it no longer verifies.
- `verify` returns false for anything malformed: wrong length, uppercase hex, not text, a value
  that cannot be hashed. It never raises.
- Signing is deterministic: the same value and key give the same signature, in every language.
- `sign` with a secret that is not 64 hex characters is an error.

## Where it comes from in each language
| Language | Ed25519 |
|---|---|
| TypeScript | Node's built-in `crypto` signs. It is asked first when checking, and what it refuses the brick works out itself, from RFC 8032 (below) |
| Go | the standard library, `crypto/ed25519` |
| Python | not in the standard library; written out in the brick from RFC 8032 |
| Rust | not in the standard library; written out in the brick, with SHA-512, on plain 256-bit arithmetic |
| lunna | `verify_signature` is built in (it uses the Python brick); lunna cannot sign, because it holds no secrets |

All five give the same public key and signatures for RFC 8032 test vectors 1 and 2 and for the
shared vectors in SCENARIOS.md. The hand-written ones are therefore checked against two
independent, widely used implementations.

### The answer does not depend on the machine (25 Dec 2026)
RFC 8032 decides which signatures are good, and Node's own check does not always follow it: Node 24
from 24.19.0 on, and Node 26 from 26.5.0 on, refuse a signature whose first half is the neutral
point, where the equation holds. (The version of OpenSSL inside is not what decides: 24.18.1 and
24.19.0 both carry 3.5.7.) So in TypeScript a yes from Node is taken, and a no is worked out again in
the brick. A good signature costs what it did, about 0.1 ms; one that is refused about 2 ms. No Node
tried, 16 to 27, said yes where the RFC says no (1,357 signatures made for it).

## What it does not do
- **The hand-written implementations are not constant time.** Checking a signature uses only
  public data, so that is safe. Signing with them can leak the key to someone who can time the
  machine: for a key that matters, sign with a vetted library (Node's and Go's here are).
- **It does not say whose key it is.** A public key is 64 characters. Tying it to "ana" is a
  decision made where keys are declared (a gate rule, a nolo file), and that place must be protected.
- **It does not keep the secret safe.** A stolen secret key signs as its owner. There is no
  revocation or expiry here.
- **No proof in Lean.** That Ed25519 cannot be forged is a cryptographic assumption, not a theorem
  that can be checked here. What is checked is that every implementation computes the same function.

## Why It Exists
A record says "ana approved". A signature turns that from a line anyone could have typed into a
line only the holder of ana's key could have produced.

### Keys of small order are refused (29 Nov 2026)
A public key that is a point of small order (one of eight: y is 0, 1, p - 1, or one of the two
y of order 8, read mod p, with either sign bit) is refused by `verify` in every language. With
one, RFC 8032's check passes a fixed signature (R the neutral point, S = 0) for any message (the
neutral key) or for one message in four (the all-zero key and the other order-4 point): an
approver listed with such a key could be impersonated by anyone. RFC 8032 does not forbid these
keys; libsodium refuses them. All 14 encodings are in `small-order-keys.json`, which the tests of
Python, TypeScript, Go and Rust read. A signature from an ordinary key is unaffected.
