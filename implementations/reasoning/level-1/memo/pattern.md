---
reviewed: 2026-03-27
---

# Memo — Reasoning Pattern

## Pattern
Cache the result of an analysis so that if the same question arises again, you recall the answer rather than re-analyzing.

## Structure
```
Given: [a question you may encounter repeatedly + an analysis function]
Apply: [on first encounter, analyze and store the result; on repeat, retrieve from storage]
Yield: [the result — whether freshly computed or recalled from cache]
```

## When to Use
- When the same questions recur frequently and the answers don't change
- When analysis is expensive (time, effort, cognitive load) and caching is cheap
- When building institutional knowledge: decisions documented so they don't need re-debating
- When you notice yourself solving the same problem for the second time

## How It Works
1. When a question arrives, check if you've answered it before (by matching the key)
2. If cached: return the stored answer immediately
3. If not cached: perform the full analysis, store the result with its key, and return it
4. Provide a way to invalidate the cache when underlying conditions change
5. Optionally limit cache size so old, unused answers are evicted

## Example
A legal team gets asked: "Can we use this open-source license for commercial products?" The first time, they spend hours researching. They memo the result: "MIT license: yes, with attribution." When the question comes up again six months later, the answer is instant. But if the company's licensing policy changes, the cache is invalidated and re-analysis is triggered.

## Failure Modes
- Stale cache: conditions changed but you're still serving the old answer
- Wrong cache key: treating different questions as the same because they look similar on the surface
- Cache-without-understanding: having the answer but not knowing why, making you unable to adapt
- Never invalidating: treating all cached knowledge as eternal truth

## Composes With
- **equals**: Determines whether a new question matches a cached key
- **pipe**: Memo expensive intermediate steps in a pipeline
- **guard**: Validate that cached answers are still applicable before returning them
- **timeout**: Cached answers with a time-to-live automatically expire

## Antidote
**loop** — When memo prevents fresh thinking by always returning old answers, loop forces iterative re-examination from scratch.
