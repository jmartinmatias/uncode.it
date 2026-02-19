# SCENARIOS: pair
# ⚠️ HOLDOUT

## S1: Create and access
- p = pair(1, 2)
- first(p) → 1
- second(p) → 2

## S2: Different types
- p = pair("name", 42)
- first(p) → "name"
- second(p) → 42

## S3: Nested pairs
- p = pair(pair(1, 2), pair(3, 4))
- first(first(p)) → 1
- second(second(p)) → 4

## S4: mapPair
- p = pair(1, 2)
- mapPair(x → x+1, x → x*2, p) → pair(2, 4)

## S5: mapPair with identity
- mapPair(identity, identity, pair(1,2)) → values equal to pair(1,2)

## S6: Immutability
- p = pair(1, 2)
- After any operation, first(p) still 1, second(p) still 2

## S7: Functions as values
- p = pair(x → x+1, x → x*2)
- apply(first(p), 5) → 6
- apply(second(p), 5) → 10

## S8: Pair with nothing
- p = pair(42, nothing)
- first(p) → 42
- second(p) → nothing

## S9: Linked list via pairs
- list = pair(1, pair(2, pair(3, nothing)))
- first(list) → 1
- first(second(list)) → 2
- first(second(second(list))) → 3
- second(second(second(list))) → nothing

## S10: Equality
- equals(pair(1,2), pair(1,2)) should be structurally equal
