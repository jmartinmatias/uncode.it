---
reviewed: 2026-03-27
---

# Cache — Reasoning Pattern

## Pattern
Don't re-derive what you've already concluded — store results of expensive reasoning and reuse them until they expire.

## Structure
```
Given: Reasoning tasks that recur with the same inputs, where re-derivation is expensive
Apply: Store conclusions keyed by their inputs; serve from cache on repeat queries; expire when stale
Yield: Dramatically faster responses for repeated questions, with controlled freshness
```

## When to Use
- When the same question keeps coming up and the answer hasn't changed
- When deriving the answer is expensive (time, effort, cognitive load)
- When you can define when a cached conclusion becomes stale
- When approximate freshness is acceptable (the answer from 5 minutes ago is good enough)

## How It Works
1. Receive a question or reasoning task
2. Check the cache: have you already answered this with the same inputs?
3. **Hit:** Return the cached conclusion immediately — no re-derivation
4. **Miss:** Derive the answer, store it in the cache with a TTL (time-to-live), return it
5. **Eviction:** When the cache is full, drop the least recently used conclusion to make room
6. **Expiration:** When a cached conclusion's TTL passes, treat the next request as a miss

## Example
You're a consultant who frequently gets asked "What's the market size for X?"

- First time asked about the EV market: spend 4 hours researching. Conclude "$800B by 2027." Cache it with a 6-month TTL.
- Asked again two weeks later: serve from cache instantly. "$800B by 2027." No re-research needed.
- Asked after 6 months: TTL expired. Re-research because the market has evolved. Update cache.
- Cache is full (you can hold 50 market analyses in ready memory). A new question comes in — evict the least recently requested analysis to make room.

The `wrap` operation: instead of manually checking the cache each time, wrap your research function. "cachedResearch = cache.wrap(doResearch)." Now cachedResearch automatically checks cache first.

## Failure Modes
- Stale data: TTL too long, serving outdated conclusions when the world has changed
- Cache thrashing: TTL too short, re-deriving constantly without benefit
- Cache poisoning: an incorrect conclusion gets cached and served repeatedly
- Over-caching: caching things that are cheap to re-derive, adding complexity for no benefit
- Key confusion: different questions mapping to the same cache key, returning wrong answers

## Composes With
- **Option** — Cache get returns Some(value) on hit, None on miss
- **Fetcher** — Cache sits between the consumer and the fetcher: check cache first, fetch on miss
- **Scheduler** — Schedule cache cleanup and TTL expiration checks
- **Emitter** — Emit events on hit, miss, eviction for monitoring cache effectiveness
- **Result** — The cached value itself might be a Result (caching both successes and failures)

## Antidote
Caching assumes the past answer is still valid. In rapidly changing domains (breaking news, real-time markets, evolving conversations), caching creates dangerous confidence in stale conclusions. Also, caching error results can prevent recovery — if you cache Err("service down"), you'll keep serving that error even after the service recovers. Be thoughtful about what deserves caching and what deserves fresh derivation every time.

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level3.lean` (`cache_*`) on a model; implementations are tested against them.
- **Never keep more than you have room for.** When something new comes and the shelf is full, the thing untouched longest goes.
- **Never hand out what has gone stale.**
- **What you just put away is there when you reach for it,** while it is still good.
- **What you threw away is gone.**
- **One place per thing.**
