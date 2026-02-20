# SCENARIOS: list
# ⚠️ HOLDOUT

## S1: Create and access
- const l = list(1, 2, 3); l.head() → 1; l.tail().head() → 2

## S2: Empty list
- empty().isEmpty() → true; list(1).isEmpty() → false

## S3: head/tail on empty throws
- empty().head() → throws; empty().tail() → throws

## S4: Length
- list(1, 2, 3).length() → 3; empty().length() → 0

## S5: cons prepends
- cons(0, list(1, 2)).toArray() → [0, 1, 2]

## S6: map
- list(1, 2, 3).map(x => x * 2).toArray() → [2, 4, 6]

## S7: filter
- list(1, 2, 3, 4).filter(x => x % 2 === 0).toArray() → [2, 4]

## S8: reduce
- list(1, 2, 3).reduce((a, x) => a + x, 0) → 6

## S9: concat
- list(1, 2).concat(list(3, 4)).toArray() → [1, 2, 3, 4]

## S10: reverse
- list(1, 2, 3).reverse().toArray() → [3, 2, 1]

## S11: Immutable — cons doesn't mutate
- const a = list(2, 3); const b = cons(1, a); a.toArray() → [2, 3]; b.toArray() → [1, 2, 3]

## S12: fromArray roundtrip
- fromArray([1, 2, 3]).toArray() → [1, 2, 3]

## S13: Map on empty
- empty().map(x => x * 2).isEmpty() → true

## S14: Nested operations
- list(1, 2, 3, 4, 5).filter(x => x > 2).map(x => x * 10).reduce((a, x) => a + x, 0) → 120
