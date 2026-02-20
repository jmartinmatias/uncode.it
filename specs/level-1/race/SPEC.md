# SPEC: race

## Purpose
Run multiple async functions concurrently — first one to complete wins. The "competitive execution" primitive. Useful for timeouts, fallbacks, and redundant calls.

## Interface (pseudocode)
```
race(fn1, fn2, ..., fnN) → function(input) → Promise<result>

Where:
  fn1..fnN: A → Promise<B>
  result: the resolved value of whichever fn resolves first
```

## Behavior
- Starts all functions concurrently with the same input
- Returns a promise that resolves with the first fn to complete (resolve or reject)
- If the first to settle is a rejection, race rejects
- Remaining functions continue to execute (they are not cancelled) — but their results are ignored
- Optional: race.settled(fn1, fn2, ...) — waits for first successful resolution, ignoring rejections
- Empty race (no functions): rejects with TypeError
- Single function: equivalent to calling that function directly
- Composable: race(fn1, fn2) returns a function, pipeable
