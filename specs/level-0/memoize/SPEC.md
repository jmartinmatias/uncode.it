# SPEC: memoize

## Purpose
Cache the results of a pure function. Same input → cached output instead of recomputation. The bridge between computation and memory.

## Interface (pseudocode)
```
memoize(fn) → memoized version of fn
memoize(fn, options?) → memoized version with config

Where:
  options:
    maxSize: integer (max cache entries, default unlimited)
    keyFn: (...args) → string (custom cache key generator)
```

## Behavior
- memoize(fn)(x) calls fn(x) first time, returns cached result on subsequent calls with same x
- Cache key: by default, based on argument identity/equality
- memoize(fn)(5) → computes, memoize(fn)(5) → cached
- memoize(fn)(5) then memoize(fn)(6) → computes 6, 5 is still cached
- maxSize: when exceeded, evicts oldest entry (LRU)
- keyFn: custom key generation for complex arguments
- Only valid for pure functions (same input always same output)
- Memoized function has same interface as original

## Why It Exists
- Expensive computations (deepEquals on large objects) computed once
- Recursive algorithms (fibonacci) go from O(2^n) to O(n)
- The primitive that trades space for time
- Foundation for caching at every level above
