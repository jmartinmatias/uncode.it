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
