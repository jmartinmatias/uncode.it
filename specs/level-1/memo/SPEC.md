# SPEC: memo

## Purpose
Cache results of expensive function calls. Given the same input, return the cached result instead of recomputing. The fundamental "remember" primitive.

## Interface (pseudocode)
```
memo(fn, keyFn?) → function(input) → result

Where:
  fn: A → B
  keyFn: A → string (optional, defaults to JSON.stringify)
  result: B (from cache if available, from fn if not)
```

## Behavior
- First call with input X: calls fn(X), caches result, returns it
- Subsequent calls with same input X: returns cached result, fn NOT called
- Cache key derived from keyFn(input) — default JSON.stringify for simple cases
- Custom keyFn allows controlling cache identity (e.g., by id field only)
- Cache is per-memoized-function instance (not global)
- Does NOT have a size limit by default — caller manages cache lifetime
- Optional: memo(fn, { keyFn, maxSize }) — LRU eviction when maxSize exceeded
- fn's side effects only happen on cache miss
- Async variant: `memoAsync` — caches the resolved value, not the promise
- Composable: memo(fn) returns a function, pipeable
- Provides .cache property for inspection and .clear() method for manual invalidation
