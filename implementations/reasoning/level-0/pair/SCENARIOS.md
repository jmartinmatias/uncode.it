# Pair — Scenarios

Behavioral scenarios that any implementation of pair must satisfy.

---

## S1: pair(a, b) produces a structure from which both a and b can be recovered
The constructed pair retains enough information to retrieve either component independently.

## S2: fst(pair(a, b)) ≡ a
Extracting the first component yields exactly a, unchanged.

## S3: snd(pair(a, b)) ≡ b
Extracting the second component yields exactly b, unchanged.

## S4: pair is pure — no side effects
Constructing a pair does not produce any observable side effects.

## S5: pair does not merge or transform a and b — they are preserved exactly
a and b are stored as-is; no coercion, serialization, or structural modification occurs.
