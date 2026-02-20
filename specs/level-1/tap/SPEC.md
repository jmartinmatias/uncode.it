# SPEC: tap

## Purpose
Execute a side-effect function without altering the data flow. The "peek" primitive — observe, log, debug, or trigger effects while the value passes through unchanged.

## Interface (pseudocode)
```
tap(fn) → function(value) → value

Where:
  fn: A → void (return value ignored)
  result: the original value, unchanged
```

## Behavior
- Calls fn(value) for the side effect
- Returns the original value, ignoring fn's return value
- If fn throws, tap throws (side effects can fail)
- fn receives the value but cannot modify what flows downstream
- Async variant: `tapAsync` — awaits fn, then returns original value
- Composable: tap(fn) returns a function, pipeable
- Primary use: logging, debugging, metrics, triggering external systems
- tap(fn) MUST call fn exactly once per invocation
