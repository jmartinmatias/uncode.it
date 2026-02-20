# SCENARIOS: filter
# ⚠️ HOLDOUT

## S1: Basic filter
- filter(x => x > 2)([1, 2, 3, 4]) → [3, 4]

## S2: No matches
- filter(x => x > 10)([1, 2, 3]) → []

## S3: All match
- filter(x => x > 0)([1, 2, 3]) → [1, 2, 3]

## S4: Empty array
- filter(x => true)([]) → []

## S5: Preserves order
- filter(x => x % 2 === 0)([5, 4, 3, 2, 1]) → [4, 2]

## S6: Truthy, not strict true
- filter(x => x)([0, 1, "", "hello", null, {}, false]) → [1, "hello", {}]

## S7: Index as second argument
- filter((x, i) => i % 2 === 0)(["a", "b", "c", "d"]) → ["a", "c"]

## S8: Does not mutate original
- const arr = [1, 2, 3]; filter(x => x > 1)(arr); arr → [1, 2, 3]

## S9: Returns new reference even when all match
- const arr = [1, 2]; const result = filter(x => true)(arr); result === arr → false

## S10: Predicate throws — filter throws
- filter(x => { if (x === 2) throw "boom"; return true })([1, 2, 3]) → throws "boom"

## S11: Composable in pipe
- pipe(filter(x => x > 1), map(x => x * 10))([1, 2, 3]) → [20, 30]

## S12: Objects
- filter(x => x.active)([{ id: 1, active: true }, { id: 2, active: false }]) → [{ id: 1, active: true }]
