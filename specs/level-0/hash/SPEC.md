# SPEC: hash

## Purpose
A fingerprint of a value: a short text that is the same for equal values, the same in every language, and different for different values in practice. Added 22 Nov 2026 as the base of the governance column: a log entry is sealed by the hash of the entry before it.

## Interface (pseudocode)
```
hash(value) → text of 64 lowercase hex characters     // SHA-256 of canonical(value)
canonical(value) → bytes                               // the encoding the hash is taken over
```

## Canonical encoding
| Value | Encoding |
|---|---|
| nothing | `n` |
| true, false | `t`, `f` |
| a whole number, or a float with no fractional part (1.0, -0.0, 1e300) | `di` + its exact decimal digits; -0.0 is `di0` |
| any other finite float | `dx` + the 16 hex digits of its IEEE 754 double, big-endian |
| NaN, +infinity, -infinity | `dnan`, `dinf`, `d-inf` |
| text | `s` + byte count + `:` + its UTF-8 bytes |
| list | `l` + item count + `:` + each item's encoding |
| pair (where the language has one) | `p` + both encodings |
| object | `o` + key count + `:` + for each key in code point order: the key's encoding, then the value's |
| function | an error: a function has no fingerprint |

## Behavior
- hash(x) ≡ hash(x) (deterministic: no clock, no randomness, no memory address)
- equals(a, b) ⇒ hash(a) ≡ hash(b): 1 and 1.0, 0 and -0.0, NaN and NaN, and objects with the same keys in another order all hash alike
- the result is always 64 lowercase hex characters
- the same value gives the same hash in TypeScript, Python, Go, Rust and lunna (SCENARIOS.md holds the shared vectors)
- different values give different hashes in every test; that is the property of SHA-256, tested, not proved
- pure: O(size of the value), no side effects

## Why It Exists
- Tamper evidence: a record that stores the hash of the previous record cannot be changed unnoticed
- Identity across languages: two services in two languages can agree that they hold the same value
- Cache keys and deduplication that respect equals

## Proved
proofs/lean/Uncode/Level0.lean: hash_deterministic and hash_respects_equals hold for any function of the value. That the encoding is one-to-one, and that SHA-256 does not collide, are not proved.
