# SPEC: cache

## Purpose
Key-value store with TTL, eviction, and invalidation. The "remember with expiry" cell — sits between fetcher and consumer, reducing load on external systems.

## Composed From (Level 2)
- `option` — cache hit (some) or miss (none)
- `result` — fetch-and-cache outcomes
- `scheduler` — TTL expiration
- `emitter` — cache lifecycle events

## Interface (pseudocode)
```
cache(options?) → Cache<K, V>

Options:
  maxSize: number (optional — LRU eviction when exceeded)
  defaultTTL: number (ms, optional — items expire after this)
  onEvict: (key, value) → void (optional)

cache.get(key)                → Option<V>
cache.set(key, value, ttl?)   → void
cache.has(key)                → boolean
cache.delete(key)             → boolean
cache.clear()                 → void
cache.size()                  → number
cache.keys()                  → K[]
cache.entries()               → [K, V][]
cache.wrap(fn, keyFn?)        → function  (auto-cache fn results)
cache.on(event, fn)           → unsubscribe

Events: 'hit', 'miss', 'set', 'evict', 'expire'
```

## Behavior
- get returns some(value) on hit, none() on miss
- TTL: items expire after ttl ms — expired items return none on get
- LRU eviction: when maxSize reached, least recently accessed item evicted
- set with explicit ttl overrides defaultTTL for that entry
- wrap(fn) creates a cached version: first call fetches and caches, subsequent calls return cached
- wrap keyFn: derives cache key from arguments (default: first arg)
- Expired items are lazily cleaned (on access) or eagerly (via background scheduler)
- Events enable monitoring: hit rate, eviction patterns
- Cache is in-memory, not persistent across restarts
- Thread-safe: concurrent get/set handled correctly
- delete returns true if key existed, false if not
