# SCENARIOS: memoize
# ⚠️ HOLDOUT

## S1: Caches result
- callCount = 0
- fn = x → { callCount++; return x * 2 }
- mfn = memoize(fn)
- mfn(5) → 10, callCount = 1
- mfn(5) → 10, callCount still 1

## S2: Different args → different cache entries
- mfn(5) → 10, mfn(6) → 12
- Both cached independently

## S3: Same interface
- memoize(add)(5, 3) → 8 (multi-arg works)

## S4: maxSize eviction
- mfn = memoize(fn, {maxSize: 2})
- mfn(1), mfn(2), mfn(3) → oldest (1) evicted
- mfn(1) recomputes

## S5: Custom keyFn
- mfn = memoize(fn, {keyFn: obj → obj.id})
- mfn({id: 1, name: "a"}) and mfn({id: 1, name: "b"}) → same cache entry

## S6: No maxSize = unlimited
- memoize(fn) caches everything forever

## S7: Works with compose
- compose(memoize(expensive), transform) caches the expensive part

## S8: Preserves errors
- If fn throws for input x, memoized version also throws (does NOT cache errors)

## S9: Reference equality for cache key (default)
- mfn(5) cached, mfn(5) hits cache (same primitive)
- mfn({a:1}) and mfn({a:1}) may NOT hit cache (different object references)
- Use keyFn for deep equality caching
