# SPEC: noop

## Purpose
The "do nothing" function. The identity element for side effects. Where identity preserves a value, noop preserves absence — it accepts anything and returns nothing.

## Interface (pseudocode)
```
noop(...args) → undefined
```

## Behavior
- Accepts any number of arguments (variadic)
- Ignores all arguments
- Returns undefined
- Has no side effects
- This is the zero element of side-effect composition
- Where identity is: f(x) → x, noop is: f(...) → void

## Why It Exists
- Default callback where a function is required but no action needed
- Placeholder in pipes where a tap slot exists but no observer
- The void equivalent of identity
- Prevents "undefined is not a function" errors in composition
