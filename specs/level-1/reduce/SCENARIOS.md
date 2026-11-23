# SCENARIOS: reduce
# ⚠️ HOLDOUT

## S1: Sum with initial value
- reduce((acc, x) => acc + x, 0)([1, 2, 3, 4]) → 10

## S2: Sum without initial value
- reduce((acc, x) => acc + x)([1, 2, 3, 4]) → 10

## S3: String concatenation
- reduce((acc, x) => acc + x, "")(["a", "b", "c"]) → "abc"

## S4: Build object from array
- reduce((acc, x) => ({ ...acc, [x]: true }), {})([\"a\", \"b\"]) → { a: true, b: true }

## S5: Empty array with initial value
- reduce((acc, x) => acc + x, 0)([]) → 0

## S6: Empty array without initial value — throws
- reduce((acc, x) => acc + x)([]) → throws TypeError

## S7: Single element, no initial value — returns element
- reduce((acc, x) => acc + x)([42]) → 42

## S8: Single element with initial value — calls reducer once
- reduce((acc, x) => acc + x, 10)([5]) → 15

## S9: Index passed to reducer
- reduce((acc, x, i) => acc + i, 0)([10, 20, 30]) → 3 (0 + 1 + 2)

## S10: Composable in pipe
- pipe(filter(x => x > 1), reduce((a, x) => a + x, 0))([1, 2, 3]) → 5

## S11: Does not mutate original
- const arr = [1, 2, 3]; reduce((a, x) => a + x, 0)(arr); arr → [1, 2, 3]

## S12: Reducer throws — reduce throws
- reduce((a, x) => { if (x === 2) throw "boom"; return a + x }, 0)([1, 2, 3]) → throws "boom"

## S13: An ordinary two-argument reducer works
- reduce((acc, x) => acc + x, 0)([1, 2, 3]); in Python also reduce(operator.add, 0) and reduce(min)([3, 9, 4])
- Expected: 6, 6, and 3 (not an error, and not 1)

## S14: An explicit empty start value is a start value
- reduce((acc, x) => (acc ?? 100) + x, undefined)([1, 2])  (Python: None)
- Expected: 103

## S15: A plain function that returns a promise is waited for (async variant)
- reduceAsync((acc, x) => promise of acc + x, 0)([1, 2, 3])
- Expected: 6
