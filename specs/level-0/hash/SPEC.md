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
| text | `s` + byte count + `:` + its UTF-8 bytes; a lone surrogate (TypeScript, Python, lunna) or a byte that is not valid UTF-8 (Go) counts as U+FFFD |
| list | `l` + item count + `:` + each item's encoding |
| pair (where the language has one) | `p` + both encodings |
| object | `o` + key count + `:` + for each key in the order of its encoded bytes (code point order for valid text): the key's encoding, then the value's |
| function | an error: a function has no fingerprint |
| a value with more than 200 lists, pairs and objects one inside the other | an error: "hash: a value nested deeper than 200 lists and objects has no canonical encoding" |

## Behavior
- hash(x) ≡ hash(x) (deterministic: no clock, no randomness, no memory address)
- equals(a, b) ⇒ hash(a) ≡ hash(b): 1 and 1.0, 0 and -0.0, NaN and NaN, and objects with the same keys in another order all hash alike
- the result is always 64 lowercase hex characters
- the same value gives the same hash in TypeScript, Python, Go, Rust and lunna (SCENARIOS.md holds the shared vectors)
- different values give different hashes in every test; that is the property of SHA-256, tested, not proved
- pure: O(size of the value), no side effects
- Python: a member of an enum that is a number or a text (`class Level(int, Enum)`) is its value. Until 24 Dec 2026 a whole number of this kind was hashed by its name, though it equals the number and JSON writes the number

## Text that is not valid Unicode (29 Nov 2026)
A JSON escape such as `"\ud800"` gives a lone surrogate, which has no UTF-8 form, and a Go string
can hold bytes that are not UTF-8. Until 29 Nov 2026 TypeScript hashed a lone surrogate as U+FFFD,
Go's JSON reader had already replaced it with U+FFFD before any code saw it, Python and lunna
refused it, and Go hashed invalid bytes as they were although its JSON writer stores each one as
U+FFFD (so such a Go log checked out until it was saved and read back). Now every language takes
U+FFFD, as Go's JSON reader and writer and JavaScript's UTF-8 encoder do; that is the only choice
Go can follow. So `"a\ud800"` and `"a\ufffd"` hash alike, as they read alike to Go. An object with two
keys that are the same text under this rule is refused (30 Nov 2026): it would be written with the
same key twice. One limit stays: Go's JSON reader has merged such keys before any code sees them,
so an object read from JSON by Go is hashed with one of them, where the others refuse it. `scripts/hash_diff.py` compares Python, lunna, TypeScript and Go on
random values, with and without such text.

## A value nested too deep (7 Dec 2026)
A value with more than 200 lists and objects one inside the other has no canonical encoding, in
every language, and the error names the limit. 200 is `MAX_DEPTH` of the level 0 brick
`valid-text`, and depth is counted as there: a text under 200 lists is 200 deep and has a hash,
an empty list under 200 lists is 201 deep and has none. A value that holds itself is too deep.
Until this day there was no limit. Python stopped with a RecursionError about 490 lists down and
TypeScript with a stack overflow a few thousand down, both of which a caller can catch, but as
errors that say nothing; Go ended the process with a stack overflow, which nothing can catch, on
a value that holds itself. The count is kept in the walk hash already does, so it costs no second walk. `specs/level-0/valid-text/SPEC.md`
holds the measurements behind 200. lunna's built-in `hash`, which lives in the lunna runner,
follows the same rule. `scripts/hash_diff.py` runs the five languages on values 198 to 202 and 300 deep.
The answer does not depend on how deep the caller already is: Python's walk keeps its own list and does not call itself (until 7 Dec 2026 it did, so a caller about 580 calls deep got a bare RecursionError for a value 200 deep).

## Why It Exists
- Tamper evidence: a record that stores the hash of the previous record cannot be changed unnoticed
- Identity across languages: two services in two languages can agree that they hold the same value
- Cache keys and deduplication that respect equals

## Proved
proofs/lean/Uncode/Level0.lean: hash_respects_equals holds for any function of the value. That the encoding is one-to-one, and that SHA-256 does not collide, are not proved.
