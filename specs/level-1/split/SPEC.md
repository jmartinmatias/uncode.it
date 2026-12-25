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

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **One result per function, in the order of the functions**: the result at a position is that function's own, for the same input as every other. The order they finish in does not matter.
- **No functions give no results; one function gives its one result.**
- **Two lists of functions, one after the other, give the two lists of results, one after the other.**
- **It succeeds exactly when every function does**, and then with one result per function.
- **When a function fails, its failure comes out and there are no partial results.** One after the other: the first failure by position, and the functions after it are not run. At once: all are started, and the failure of the first by position comes out.
- **A failure always arrives the way failures arrive in that variant**: the async variant gives a rejected promise even when a plain function throws straight away.
- **Whatever a function returns is waited for** in the async variant.
- The brick does not change the input between calls. It cannot stop a function from changing an input the others also see: pass values that are not changed in place.
- Go: `SplitAll` for functions that cannot fail, `SplitErr` one after the other, `SplitConcurrent` at once. In `SplitConcurrent` a function that panics fails with an error that says so: its goroutine is its own, so nobody else could recover the panic.
