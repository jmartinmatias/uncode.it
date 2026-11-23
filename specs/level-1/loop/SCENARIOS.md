# SCENARIOS: loop
# ⚠️ HOLDOUT

## S1: mapOver basic
- mapOver(x => x * 2)([1, 2, 3]) → [2, 4, 6]

## S2: mapOver empty array
- mapOver(x => x * 2)([]) → []

## S3: mapOver with index
- mapOver((x, i) => `${i}:${x}`)(["a", "b"]) → ["0:a", "1:b"]

## S4: filterBy basic
- filterBy(x => x > 2)([1, 2, 3, 4]) → [3, 4]

## S5: filterBy none match
- filterBy(x => x > 100)([1, 2, 3]) → []

## S6: reduceInto sum
- reduceInto((acc, x) => acc + x, 0)([1, 2, 3]) → 6

## S7: reduceInto with objects
- reduceInto((acc, item) => ({...acc, [item.key]: item.val}), {})([{key:"a",val:1}]) → {a: 1}

## S8: iterateUntil — countdown
- step: n => n - 1, done: n => n <= 0, initial: 5
- Expected: 0

## S9: iterateUntil — safety limit
- step: n => n + 1, done: () => false, maxIterations: 100
- Expected: stops at 100, returns state at that point (not infinite loop)

## S10: Does not mutate input array
- const arr = [1,2,3]; mapOver(x => x*2)(arr); arr still [1,2,3]

## S11: Curried — pipe compatible
- pipe(filterBy(x => x > 0), mapOver(x => x * 2))([-1, 2, 3]) → [4, 6]

## S12: Async mapOver
- mapOverAsync(async x => fetch(x))(urls) → Promise<responses[]>

## S13: The reporting form says how it ended
- step n => n - 1, done n => n <= 0, from 5, limit 100 → { state: 0, done: true, steps: 5 }
- step n => n + 1, done () => false, from 0, limit 100 → { state: 100, done: false, steps: 100 }

## S14: A state that already satisfies the condition is not stepped
- step counts its calls; done () => true; from 7
- Expected: 7, with the step never called

## S15: A limit of zero takes no step
- step n => n + 1, done () => false, limit 0, from 5
- Expected: 5 (Go: the default limit applies instead)

## S16: A plain function that returns a promise is waited for (async variants)
- mapOverAsync(x => promise of x + 1)([1, 2]) → [2, 3]
