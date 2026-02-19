# SPEC: tap

## Purpose
Execute a side-effect without changing the value flow. The controlled window for impurity in a pure pipeline. Look at the value, do something with it (log, record, emit), then pass it through unchanged.

## Interface (pseudocode)
```
tap(fn) → function(value) → value

Where:
  fn: value → void (side-effect, return value ignored)
```

## Behavior
- tap(fn)(x) calls fn(x), ignores fn's return, returns x
- The original value passes through unchanged
- tap(fn) is the ONLY Level 0 primitive that permits side effects
- Purpose: logging, debugging, metrics, event emission
- tap(identity)(x) = x (no-op tap)
- Multiple taps compose: pipe(tap(log), tap(record), transform)
- If fn throws, the error propagates (tap does not swallow errors)

## Why It Exists
- Pure pipelines need a controlled escape hatch for side effects
- pipe(validate, tap(log), transform, tap(record), send)
- Without tap, you'd break purity to add logging
- By making side-effects explicit and contained, the pipeline stays readable
