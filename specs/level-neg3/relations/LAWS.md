# LAWS: Relations

Verified against Level 0: `equals`, `deepEquals`, `compare`

Added 22 Nov 2026. These are the two laws level 0 leans on most, and where its bugs were found:
NaN broke compare's ordering, and Python's equals and deepEquals disagreed on 1 and 1.0.

## Equivalence (what equals must be)
- equals(a, a) ≡ true                          (reflexive, NaN included)
- equals(a, b) ≡ equals(b, a)                  (symmetric)
- equals(a, b) and equals(b, c) ⇒ equals(a, c) (transitive)
- The same three hold for deepEquals on nested data
- deepEquals(a, b) ≡ equals(a, b) for single values (the two never disagree)

## Total order (what compare must be)
- compare(a, b) ∈ {-1, 0, 1}                   (always answers, for every pair)
- compare(a, a) ≡ 0                            (reflexive, NaN included)
- compare(a, b) = -1 ⇔ compare(b, a) = 1       (consistent)
- compare(a, b) = -1 and compare(b, c) = -1 ⇒ compare(a, c) = -1   (transitive)
- compare(a, b) = 0 ⇔ equals(a, b)             (agrees with equals)

## Proved
proofs/lean/Uncode/LevelNeg3.lean, section relations. Numbers include NaN; nested data is
JSON-like (see Level0.lean). Strings are not modelled: their order differs between languages
(see specs/level-neg1/SUBSTRATE.md, "Text").
