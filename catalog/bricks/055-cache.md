# 055 · cache

Level 3 (Components) · family: State · introduced 2026-03-03

## What it is

Key-value store with TTL, eviction, and invalidation. The "remember with expiry" cell — sits between fetcher and consumer, reducing load on external systems.

## Interface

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

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [option](047-option.md) (level 2).

## Used by

[api-gateway](064-api-gateway.md) (level 4), [auth-system](065-auth-system.md) (level 4), [data-pipeline](067-data-pipeline.md) (level 4), [notification-system](069-notification-system.md) (level 4), [agent](071-agent.md) (level 5).

A change here reaches 11 bricks in all. Beyond the ones above, through them: [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

8 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `cache_never_over_the_limit`: A cache never holds more than its size, whatever is done to it.
- `cache_expired_is_never_given`: A value that has expired is never given: a get gives a value only from an entry still good.
- `cache_get_after_set`: What was just set is there: a get right after a set, while the entry is good, gives the value set (for a cache of size at least one).
- `cache_deleted_misses`: After a delete the key misses, whatever it held.
- `cache_keys_are_unique`: Each key is in the cache at most once.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/cache` |
| Python | `implementations/python/level-3/cache` |
| Go | `implementations/go/level-3/cache` |
| Rust | `implementations/rust/level-3/src/cache.rs` |
| lunna | `implementations/lunna/level-3/cache.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/cache` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/cache_diff.py`, 600 cases.

## Faults found

3 rows in `BUGS.md`: 2 failed the spec as it stood, 1 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 451, 456, 458.

## Spec

`specs/level-3/cache/SPEC.md`, `specs/level-3/cache/SCENARIOS.md`
