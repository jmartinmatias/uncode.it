# SPEC: constant

## Purpose
Creates a function that always returns the same value, ignoring its input. The factory of fixed values.

## Interface (pseudocode)
```
constant(value) → function(anything) → value
```

## Behavior
- constant(x)() returns x
- constant(x)(y) returns x (ignores y)
- constant(x)(a)(b)(c) — only first call matters, returns x
- The returned value must be the exact same reference (not a copy)
- Works with any type of value
- The returned function accepts any input (and ignores it)

## Why It Exists
- Default branches: if-then(pred, transform, constant(fallback))
- Thunks: deferred evaluation of a known value
- Configuration: functions that return fixed config regardless of context
