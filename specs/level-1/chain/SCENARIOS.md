# SCENARIOS: chain
# ⚠️ HOLDOUT

## S1: Empty
- verify(empty()) is true; head(empty()) is GENESIS, 64 zeros

## S2: Built chains verify
- verify(build(xs)) for any list xs; entries(build(xs)) ≡ xs

## S3: Append is pure
- append(c, e) returns a new chain; c still has its old length and still verifies

## S4: A changed entry is found, and where
- change the entry of link i, keep its seals: first_broken is i

## S5: A forged seal breaks the next link
- change the entry of link 0 and recompute its seal: first_broken is 1

## S6: Removed or swapped links
- remove link 1 of three: first_broken is 1; swap links 0 and 1: first_broken is 0; drop link 0: not valid

## S7: A cut tail verifies
- the first two links of a three-link chain verify; their head differs from the full chain's head

## S8: Same content is not a change
- replacing 1 by 1.0, or {a: 1, b: 2} by {b: 2, a: 1}, leaves the chain valid

## S9: Order matters
- the heads of [a, b], [b, a], [a], [a, b, b] and [] are five different texts

## S10: A function cannot be logged
- append(empty(), x → x) is an error

## S11: Shared vectors (the same in every language)
| Entries | head |
|---|---|
| ["a"] | `3352a73659d1372837b988390ded252fb31954a696aba8c549089d9886c49300` |
| [1, "a", nothing] | `483eb17c65f7d8c4f77c73c1cc9cde32b670a0cb49be980182b8ad8922c8fdc2` |
| [{who: "agent", did: "refund", amount: 12.5}, {who: "ana", did: "approve"}] | `dce5a30d7df8649e2012f0c7fe5d6d6e392980bf80caecde2dee9ca26b19d599` |
