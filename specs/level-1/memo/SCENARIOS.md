# SCENARIOS: memo
# ⚠️ HOLDOUT

## S1: Caches result
- let count = 0; const fn = memo(x => { count++; return x * 2 }); fn(5); fn(5); count → 1

## S2: Returns correct result
- const fn = memo(x => x * 2); fn(5) → 10; fn(5) → 10

## S3: Different inputs cached separately
- let count = 0; const fn = memo(x => { count++; return x * 2 }); fn(5); fn(6); count → 2

## S4: Custom key function
- const fn = memo(obj => obj.x * 2, obj => obj.id); fn({ id: 1, x: 5 }) → 10; fn({ id: 1, x: 99 }) → 10 (cached by id)

## S5: Cache is per-instance
- const fn1 = memo(x => x * 2); const fn2 = memo(x => x * 2); fn1(5); fn2.cache has no entries for 5

## S6: .clear() invalidates cache
- const fn = memo(x => x * 2); fn(5); fn.clear(); let count = 0; const fn2 = memo(x => { count++; return x * 2 }); fn2(5); fn2.clear(); fn2(5); count → 2

## S7: Null/undefined as input
- const fn = memo(x => x === null ? "null" : "other"); fn(null) → "null"; fn(null) → "null" (cached)

## S8: Object input with default JSON key
- const fn = memo(x => x.a + x.b); fn({ a: 1, b: 2 }) → 3; fn({ a: 1, b: 2 }) → 3 (cached)

## S9: Composable in pipe
- const expensive = memo(x => x * 2); pipe(x => x + 1, expensive)(5) → 12

## S10: maxSize LRU eviction
- const fn = memo(x => x * 2, { maxSize: 2 }); fn(1); fn(2); fn(3); fn(1) — fn(1) should recompute (evicted)

## S11: Async memo
- let count = 0; const fn = memoAsync(async x => { count++; return x * 2 }); await fn(5); await fn(5); count → 1

## S12: Fn that returns undefined is still cached
- let count = 0; const fn = memo(x => { count++; return undefined }); fn(1); fn(1); count → 1
