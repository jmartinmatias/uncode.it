# SPEC: cache

## Purpose
Key-value store with TTL, eviction, and invalidation. The "remember with expiry" cell: sits between fetcher and consumer, reducing load on external systems.

## Composed From (Level 2)
- `option`: cache hit (some) or miss (none)
- `result`: fetch-and-cache outcomes
- `scheduler`: TTL expiration
- `emitter`: cache lifecycle events

## Interface (pseudocode)
```
cache(options?) → Cache<K, V>

Options:
  maxSize: number (optional: LRU eviction when exceeded)
  defaultTTL: number (ms, optional: items expire after this)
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
- TTL: items expire after ttl ms: expired items return none on get
- LRU eviction: when maxSize reached, least recently accessed item evicted
- set with explicit ttl overrides defaultTTL for that entry
- wrap(fn) creates a cached version: first call fetches and caches, subsequent calls return cached
- wrap keyFn: derives cache key from arguments (default: first arg)
- The default key is the first argument itself, not its text (25 Dec 2026). In TypeScript an object, a
  list or a function is not cached, and in Python what cannot be a key (a list, a dict) is not: give a
  keyFn for those. In Python the first argument may be given by name, and two that are equal are one
  key, as in a dict: 1, 1.0 and True. Two functions wrapped by one cache share its keys: give each its
  own cache, or a keyFn
- Expired items are lazily cleaned (on access) or eagerly (via background scheduler)
- Events enable monitoring: hit rate, eviction patterns
- A handler (and onEvict) may use the cache it hears from: it is called when no lock is held against it
- Cache is in-memory, not persistent across restarts
- Thread-safe: concurrent get/set handled correctly
- delete returns true if key existed, false if not

## Rules proved (29 Nov 2026)
Proved in Lean (`cache_*` in `proofs/lean/Uncode/Level3.lean`) on a model: entries kept least
recently used first, time a number given with every operation, an entry good while the time has not
passed its expiry. The code is tested against these rules, not proved.
- **A cache never holds more than its size,** whatever is done to it.
- **An expired value is never given:** a get gives a value only from an entry still good.
- **What was just set is there:** a get right after a set, while the entry is good, gives the value.
- **After a delete the key misses.**
- **Each key is held at most once.**

### The code against the definition itself (29 Nov 2026)
`scripts/cache_diff.py` runs the model's definitions, through Lean's interpreter
(`proofs/lean/diff/CacheDiff.lean`), beside the cache in Python, TypeScript and Go, each on a clock
the test sets (Python: the module's clock replaced; TypeScript: `Date.now` replaced; Go: the new
`Options.Now`). A size of 1 to 4, up to 16 gets, has, sets (with or without an expiry), deletes and
clears on six keys. After every operation, what it answered and which keys are held, least recently
used first, must agree. In the test suite: 600 cases, about 4,900 operations, all three agree, the
exact moment of expiry included. Four faults planted in the Python cache were caught: expiring one
tick early (21 of 600 cases disagreed), an update not making the key the most recent (70), a get
not making it the most recent (29), the wrong entry evicted (60).

### Choices made where this spec was silent (written down 29 Nov 2026; the three languages already agreed)
- **`has` is not a use:** it does not make the key the most recent; only `get` and `set` do.
- **`size` counts the entries not yet found expired;** an expired entry goes when it is next read.
- **`delete` says whether the key was there,** expired or not.
- **An entry is good up to and including its expiry time,** and gone after it.
- **Python's `get` gives an option, and a miss (`Nothing`) is now a no** in an `if`: until 29 Nov 2026
  it was truthy, so `if cache.get(key):` read a miss as a hit (BUGS row 208).

