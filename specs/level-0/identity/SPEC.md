# SPEC: identity

## Purpose
The simplest possible function. Returns its input unchanged. The zero element of function composition.

## Interface (pseudocode)
```
identity(x) → x
```

## Behavior
- Returns the exact input value, unmodified
- Works with any type
- identity(identity) returns identity
- compose(identity, f) ≡ f
- compose(f, identity) ≡ f
- This is the mathematical identity function

## Why It Exists
- Empty pipe needs a default: pipe() = identity
- Placeholder where a function is required but no transform needed
- The unit element of composition (like 0 for addition, 1 for multiplication)
