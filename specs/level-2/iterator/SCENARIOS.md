# SCENARIOS: iterator
# ⚠️ HOLDOUT

## S1: range
- iter.range(1, 5).toArray() → [1, 2, 3, 4]

## S2: range with step
- iter.range(0, 10, 3).toArray() → [0, 3, 6, 9]

## S3: from array
- iter.from([1, 2, 3]).toArray() → [1, 2, 3]

## S4: Lazy — no computation until consumed
- let count = 0; const it = iter.generate(() => { count++; return count }, 0); count → 0; it.next(); count → 1

## S5: map is lazy
- let count = 0; const it = iter.range(1, 100).map(x => { count++; return x * 2 }); it.next(); count → 1

## S6: filter is lazy
- iter.range(1, 10).filter(x => x % 2 === 0).toArray() → [2, 4, 6, 8]

## S7: take
- iter.range(1, Infinity).take(5).toArray() → [1, 2, 3, 4, 5]

## S8: skip
- iter.range(1, 10).skip(3).toArray() → [4, 5, 6, 7, 8, 9]

## S9: takeWhile
- iter.range(1, Infinity).takeWhile(x => x < 5).toArray() → [1, 2, 3, 4]

## S10: zip
- iter.from([1, 2, 3]).zip(iter.from(["a", "b", "c"])).toArray() → [[1, "a"], [2, "b"], [3, "c"]]

## S11: generate (infinite, fibonacci)
- iter.generate(([a, b]) => [b, a + b], [0, 1]).map(([a]) => a).take(7).toArray() → [0, 1, 1, 2, 3, 5, 8]

## S12: Chained lazy operators
- iter.range(1, 100).filter(x => x % 3 === 0).map(x => x * 10).take(3).toArray() → [30, 60, 90]

## S13: repeat
- iter.repeat("x").take(4).toArray() → ["x", "x", "x", "x"]

## S14: Single-pass exhaustion
- const it = iter.from([1, 2]); it.next() → { value: 1, done: false }; it.next() → { value: 2, done: false }; it.next() → { done: true }

## S15: reduce
- iter.range(1, 5).reduce((a, x) => a + x, 0) → 10
