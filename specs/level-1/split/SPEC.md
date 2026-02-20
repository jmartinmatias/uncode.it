# SPEC: split

## Purpose
Fan-out: send one input to multiple functions in parallel. Each function receives the same input independently. The "broadcast" primitive.

## Interface (pseudocode)
```
split(fn1, fn2, ..., fnN) → function(input) → [result1, result2, ..., resultN]

Where:
  fn1: A → B
  fn2: A → C
  ...
  result: tuple of all results, ordered by function position
```

## Behavior
- Calls all functions with the same input
- Returns an array of results, ordered by function index (not completion time)
- Sync version: functions execute sequentially but all receive original input
- Async variant: `splitAsync` — runs all concurrently, awaits all, preserves order
- If any function throws, split throws (fail-fast)
- Empty split (no functions): returns empty array
- Single function: returns [fn(input)]
- Does NOT mutate the input between calls
- Composable: split(fn1, fn2) returns a function, pipeable
- The inverse of join
