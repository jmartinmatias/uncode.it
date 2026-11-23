# SCENARIOS: map
# ⚠️ HOLDOUT

## S1: Basic transformation
- map(x => x * 2)([1, 2, 3]) → [2, 4, 6]

## S2: Type change
- map(x => x.toString())([1, 2, 3]) → ["1", "2", "3"]

## S3: Empty array
- map(x => x * 2)([]) → []

## S4: Single element
- map(x => x + 1)([5]) → [6]

## S5: Preserves order
- map(x => x.toUpperCase())(["c", "a", "b"]) → ["C", "A", "B"]

## S6: Index as second argument
- map((x, i) => `${i}:${x}`)(["a", "b", "c"]) → ["0:a", "1:b", "2:c"]

## S7: Does not mutate original
- const arr = [1, 2, 3]; map(x => x * 2)(arr); arr → [1, 2, 3]

## S8: Fn throws — map throws, no partial results
- map(x => { if (x === 2) throw "boom"; return x })([1, 2, 3]) → throws "boom"

## S9: Composable in pipe
- pipe(map(x => x + 1), map(x => x * 2))([1, 2, 3]) → [4, 6, 8]

## S10: Objects in, objects out
- map(x => ({ ...x, done: true }))([{ id: 1 }, { id: 2 }]) → [{ id: 1, done: true }, { id: 2, done: true }]

## S11: Async map preserves order
- mapAsync(async x => x * 2)([1, 2, 3]) → Promise<[2, 4, 6]>

## S12: Large collection (1000 elements)
- map(x => x + 1)(Array.from({ length: 1000 }, (_, i) => i)) → [1, 2, ..., 1000]

## S13: fn is called exactly once per element, in order
- count the calls over [a, b, c]
- Expected: three calls, on a, b, c in that order

## S14: An optional second parameter does not receive the index (Python)
- map(round)([1.26, 2.57, 3.14159])
- Expected: [1, 3, 3], not [1.0, 2.6, 3.14]

## S15: A plain function that returns a promise is waited for (async variant)
- mapAsync(x => promise of x + 1)([1, 2])
- Expected: [2, 3], not two un-run promises
