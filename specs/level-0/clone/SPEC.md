# SPEC: clone

## Purpose
Create an independent deep copy of a value. The "isolation" primitive: ensures downstream mutations cannot affect the original. Without clone, composition with impure functions is unsafe.

## Interface (pseudocode)
```
clone(value) → deepCopy

Where:
  value: any
  deepCopy: structurally identical but referentially independent
```

## Behavior
- Primitives (number, string, boolean, null, undefined): returned as-is (already immutable)
- Objects: recursively copied: every nested object/array is a new reference
- Arrays: recursively copied: each element is cloned
- Dates: new Date with same timestamp
- RegExp: new RegExp with same pattern and flags
- Maps/Sets: new Map/Set with cloned entries
- Functions: returned as-is (functions are not cloned)
- Circular references: detected and preserved (clone of circular === circular clone, not infinite loop)
- Prototype chain: NOT preserved: clone produces plain objects (opinionated: clone is for data, not class instances)
- Symbols as keys: preserved
- undefined values in objects: preserved
- The clone shares no references with the original (except functions and primitives)
- Go: private struct fields are copied too. A `reflect.Type` and a `*time.Location` are returned as they are. A pointer into a struct or slice that is copied as well gets its own copy of what it points to; it does not point into the new struct
