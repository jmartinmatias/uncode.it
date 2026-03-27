# Memo — Scenarios

Behavioral scenarios that any implementation of memo must satisfy.

---

## S1: First call executes computation and caches result
On the initial invocation for given arguments, the underlying function runs and its result is stored.

## S2: Subsequent calls with same args return cached value without recomputing
After the first call, identical arguments retrieve the stored result; the function is not called again.

## S3: memo(fn) ≡ memoize(fn) — memo is the curried/lazy form
memo and memoize produce equivalent behavior; memo may differ only in how it is constructed or applied.

## S4: Cache is per-instance — two separate memo wrappers have independent caches
Wrapping the same function twice yields two memoized versions that do not share a cache.

## S5: Cache hit is indistinguishable from cache miss in terms of return value
The value returned on a cache hit is strictly equal to what the function would have returned on a fresh call.
