# SPEC: nothing

## Purpose
The absence of a value. The zero of data. Every type system needs a way to represent "there is no value here" without crashing.

## Interface (pseudocode)
```
nothing                              → the singleton absence value
isNothing(value) → boolean           → true if value is nothing
withDefault(value, fallback) → value or fallback if value is nothing
```

## Behavior
- nothing is a single, unique value representing absence
- isNothing(nothing) → true
- isNothing(anything_else) → false
- isNothing(0) → false (zero is a value, not nothing)
- isNothing("") → false (empty string is a value, not nothing)
- isNothing(false) → false (false is a value, not nothing)
- withDefault(nothing, 42) → 42
- withDefault(5, 42) → 5
- nothing is distinct from language-level null/nil/undefined, but maps to them idiomatically
- equals(nothing, nothing) → true
- pair(nothing, nothing) is a valid pair (not an error)

## Why It Exists
- Terminates linked lists: pair(3, nothing) = end of list
- Represents optional values without null pointer exceptions
- The identity element of "or": orFn(isNothing, isSomething)
- Foundation for option/maybe type at Level 3
