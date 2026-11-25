# SPEC: filter

## Purpose
Keep only elements that satisfy a predicate. The fundamental "select subset" primitive. Preserves element values, reduces collection size.

## Interface (pseudocode)
```
filter(predicate) → function(collection) → filteredCollection

Where:
  predicate: A → boolean
  collection: Iterable<A>
  result: Iterable<A> (subset where predicate returned truthy)
```

## Behavior
- Applies predicate to each element, keeps those where predicate returns truthy
- Preserves order of kept elements
- Does NOT mutate the original collection
- Predicate receives (element, index) — index is optional second argument
- Truthy, not strict true — 1, "yes", {}, [] all pass
- If predicate throws on any element, filter throws
- Empty collection → empty collection
- No matches → empty collection
- All match → same collection (new reference)
- Async variant: `filterAsync` — awaits predicate for each element
- Composable: filter(predicate) returns a function, pipeable
- Curried: filter(predicate) returns a function waiting for the collection

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **Nothing is invented and the order is kept**: the result is the collection with elements left out.
- **Everything kept passes the test, and everything that passes is kept.**
- **Never longer than the input. Filtering twice with the same test is filtering once. Two filters in a row are one filter that asks for both.**
- **The predicate is called exactly once per element, in order.** A predicate that remembers what it has seen (keep the first of each value) must work.
- **"Truthy" is the language's own rule.** In TypeScript an empty list or object passes; in Python an empty list, dict or string does not. (The line above that lists `{}` and `[]` as passing describes TypeScript.) Go predicates return a boolean.
- **The index** follows the rule in the map spec: in Python only a predicate that requires it receives it.
- **Whatever the predicate returns is waited for** in the async variant before it is judged.

### A test that remembers (rules added 25 Nov 2026)
The rules above treat the test as a plain function. A test may keep notes between calls ("have I seen this before?"), and then it matters how often it is called. Three more rules, on a filter whose test carries its notes along:
- **The test is called once for each element, in order.**
- **With a test that keeps no notes this is the plain filter.**
- **"Is this the first time?" keeps the first of each and nothing twice.**

The fault this covers was found by reading: in Go the test ran twice per element, so a test that remembers kept nothing.
