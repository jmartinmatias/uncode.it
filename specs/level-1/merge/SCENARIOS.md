# SCENARIOS: merge
# ⚠️ HOLDOUT

## S1: Simple object merge
- merge({ a: 1 }, { b: 2 }) → { a: 1, b: 2 }

## S2: Object conflict — right wins
- merge({ a: 1 }, { a: 2 }) → { a: 2 }

## S3: Deep merge
- merge({ a: { x: 1, y: 2 } }, { a: { y: 3, z: 4 } }) → { a: { x: 1, y: 3, z: 4 } }

## S4: Array concatenation
- merge([1, 2], [3, 4]) → [1, 2, 3, 4]

## S5: Three-way merge
- merge({ a: 1 }, { b: 2 }, { c: 3 }) → { a: 1, b: 2, c: 3 }

## S6: Three-way conflict — rightmost wins
- merge({ a: 1 }, { a: 2 }, { a: 3 }) → { a: 3 }

## S7: Null/undefined skipped
- merge({ a: 1 }, null, { b: 2 }) → { a: 1, b: 2 }
- merge(undefined, { a: 1 }) → { a: 1 }

## S8: Does not mutate inputs
- const a = { x: 1 }; const b = { y: 2 }; merge(a, b); a → { x: 1 }; b → { y: 2 }

## S9: Arrays inside objects are replaced, not merged
- merge({ items: [1, 2] }, { items: [3, 4] }) → { items: [3, 4] }

## S10: Mismatched types — throws
- merge({ a: 1 }, [1, 2]) → throws TypeError

## S11: Empty inputs
- merge({}, { a: 1 }) → { a: 1 }
- merge([], [1, 2]) → [1, 2]

## S12: Deeply nested (3+ levels)
- merge({ a: { b: { c: 1 } } }, { a: { b: { d: 2 } } }) → { a: { b: { c: 1, d: 2 } } }

## S13: The result shares nothing with the inputs
- r = merge({ keep: { x: 1 }, list: [1, 2] }, { other: { y: 2 }, arr: [{ z: 1 }] }); then change r.keep.x, r.other.y, r.arr[0].z and add to r.list
- Expected: both inputs are exactly as they were. The same for merge of two lists of records.

## S14: Deep merge is applied left to right, and the grouping matters
- A = { k: { x: 1 } }, B = { k: 5 }, C = { k: { y: 2 } }
- merge(A, B, C) and merge(merge(A, B), C) → { k: { y: 2 } }
- merge(A, merge(B, C)) → { k: { x: 1, y: 2 } }

## S15: Plain values are refused
- merge(1, 2), merge("a", "b")
- Expected: type error (not 2, not "b")

## S16: With no key in common the order does not matter
- merge({ a: 1 }, { b: 2 }) and merge({ b: 2 }, { a: 1 })
- Expected: the same record
