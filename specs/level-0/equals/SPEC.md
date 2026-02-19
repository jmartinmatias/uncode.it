# SPEC: equals

## Purpose
Structural equality comparison. Determines if two values are equivalent.

## Interface (pseudocode)
```
equals(a, b) → boolean                       // direct comparison
equalsTo(value) → predicate                  // curried: equalsTo(5)(x) → x === 5
deepEquals(a, b) → boolean                   // recursive structural equality
```

## Behavior
- equals: reference equality for primitives, reference equality for objects
- deepEquals: recursive structural comparison for objects/collections
  - Two objects are deeply equal if all keys match and all values are deeply equal
  - Two arrays/lists are deeply equal if same length and all elements deeply equal
  - Handles nested structures
  - Handles circular references (must not infinite loop — detect and return false or handle)
- equalsTo: returns a predicate, useful in select/filter
  - equalsTo(5)(5) → true
  - equalsTo(5)(3) → false
- NaN equals NaN → true (unlike IEEE 754, for practical utility)
- null equals null → true
- null does NOT equal undefined (in languages with both)

## Why It Exists
- Comparison is the basis of all branching
- select cases often use equals: select([{when: equalsTo("admin"), then: ...}])
- guard conditions: guard([{check: notFn(equalsTo(null)), message: "required"}])
