# SPEC: apply

## Purpose
Function application. The most fundamental operation: give a value to a function. Everything else is sugar on top of apply.

## Interface (pseudocode)
```
apply(fn, value) → fn(value)
applyTo(value) → function(fn) → fn(value)     // flipped: value first, then function
applyAll(fn, values) → fn(v1, v2, ..., vN)    // spread application
```

## Behavior
- apply(fn, x) calls fn with x and returns the result
- applyTo(x)(fn) = apply(fn, x) — useful for applying many functions to one value
- applyAll(fn, [a, b, c]) = fn(a, b, c)
- apply(identity, x) = x
- apply(constant(y), x) = y
- Must not modify fn or value
- Lazy variant: applyLater(fn, x) → () → fn(x) (deferred application / thunk)

## Why It Exists
- The bridge between data and computation
- compose(f, g)(x) = apply(g, apply(f, x))
- Every function call is an apply. Making it explicit enables metaprogramming.
- applyTo enables point-free style: map(applyTo(5), [fn1, fn2, fn3])
