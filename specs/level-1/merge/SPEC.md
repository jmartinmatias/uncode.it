# SPEC: merge

## Purpose
Combine two or more values into one. Deep merge for objects, concatenation for arrays, composition for functions. The fundamental "combine" primitive.

## Interface (pseudocode)
```
merge(a, b, ...rest) → result

Where:
  For objects: merge({a: 1}, {b: 2}) → {a: 1, b: 2}
  For arrays: merge([1, 2], [3, 4]) → [1, 2, 3, 4]
```

## Behavior
- Objects: deep merge — nested objects are merged recursively, not overwritten
- Objects: right wins on conflict — merge({a: 1}, {a: 2}) → {a: 2}
- Objects: arrays within objects are REPLACED, not merged (opinionated — avoid ambiguity)
- Arrays: concatenation — preserves order, first array then second
- Variadic: merge(a, b, c) applies left-to-right: merge(merge(a, b), c)
- Does NOT mutate any input — always returns new
- Null/undefined inputs are treated as empty (skipped)
- Mismatched types: throws TypeError (can't merge object with array)
- Curried form: merge(a) returns function waiting for b
- Composable: usable in pipe for accumulation patterns

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **Right wins where both have a key; a key only one side has is kept.** The result has a key exactly when one of the two has it.
- **Nested records are merged, not overwritten.** In any other pairing under a shared key (plain value, list, or a record against something that is not one) the right value replaces the left.
- **Merging with an empty record changes nothing; merging a record with itself changes nothing.**
- **With no key in common, the order does not matter.** With keys in common it does.
- **Flat records can be merged in any grouping. Deep merge cannot**: with a record, then a plain value, then a record under the same key, grouping to the left loses the first record's fields. That is why merge(a, b, c) means merge(merge(a, b), c), left to right.
- **Lists: the first followed by the second.** Lengths add up, an empty list changes nothing, and the grouping does not matter.
- **The result shares nothing with the inputs.** Changing the result afterwards, at any depth, never changes what was passed in. This holds for plain data: records and lists all the way down. Other objects inside (dates, class instances, in Go anything that is not map[string]any or []any) are carried over as they are.
- **Only records and lists can be merged.** A record with a list, or any plain value (a number, a string), is refused with a type error.
- When every input is empty, the result is empty: an empty record in TypeScript, nothing in Python and Go.
