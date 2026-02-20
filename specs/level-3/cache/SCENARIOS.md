# SCENARIOS: cache
# ⚠️ HOLDOUT

## S1: Set and get
- const c = cache(); c.set("key", 42); c.get("key") → some(42)

## S2: Miss returns none
- const c = cache(); c.get("missing") → none()

## S3: TTL expiration
- const c = cache({ defaultTTL: 100 }); c.set("key", 42); c.get("key") → some(42); await delay(150); c.get("key") → none()

## S4: Explicit TTL overrides default
- const c = cache({ defaultTTL: 1000 }); c.set("key", 42, 50); await delay(100); c.get("key") → none()

## S5: LRU eviction
- const c = cache({ maxSize: 2 }); c.set("a", 1); c.set("b", 2); c.set("c", 3); c.get("a") → none(); c.get("b") → some(2); c.get("c") → some(3)

## S6: LRU updates on access
- const c = cache({ maxSize: 2 }); c.set("a", 1); c.set("b", 2); c.get("a"); c.set("c", 3); c.get("a") → some(1); c.get("b") → none()

## S7: has
- const c = cache(); c.set("key", 42); c.has("key") → true; c.has("other") → false

## S8: delete
- const c = cache(); c.set("key", 42); c.delete("key") → true; c.delete("key") → false; c.get("key") → none()

## S9: wrap
- let calls = 0; const c = cache(); const fn = c.wrap(async x => { calls++; return x * 2 }); await fn(5) → 10; await fn(5) → 10; calls → 1

## S10: clear
- const c = cache(); c.set("a", 1); c.set("b", 2); c.clear(); c.size() → 0

## S11: Events
- const c = cache(); let events = []; c.on("hit", () => events.push("hit")); c.on("miss", () => events.push("miss")); c.set("key", 42); c.get("key"); c.get("other"); events → ["hit", "miss"]

## S12: size and keys
- const c = cache(); c.set("a", 1); c.set("b", 2); c.size() → 2; c.keys() → ["a", "b"]
