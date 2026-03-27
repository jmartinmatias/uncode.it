---
reviewed: 2026-03-27
---

# Memoize — Reasoning Pattern

## Pattern
Remember the result of a previous analysis so that encountering the same question again yields an instant answer without re-derivation.

## Structure
```
Given: [a question or problem you have solved before]
Apply: [recall the previous answer instead of re-solving]
Yield: [the cached conclusion, at zero additional reasoning cost]
```

## When to Use
- When the same question keeps coming up and the answer hasn't changed
- When reasoning is expensive (complex analysis, multi-step derivation) and inputs repeat
- When building expertise: experts memoize patterns so they recognize rather than re-derive
- When the inputs are truly the same — not just similar

## How It Works
1. Solve the problem the first time through full reasoning
2. Store the result, tagged by the exact input that produced it
3. When the same input appears again, return the stored result immediately
4. Invalidate the cache when underlying assumptions change

## Example
A doctor sees hundreds of patients with sore throats. Early in their career, each case requires full differential diagnosis. After years, they've memoized: "sore throat + fever + white patches = likely strep, order rapid strep test." The reasoning was done once; now it's pattern recognition. But if a patient also has a rash, the cache key doesn't match — full reasoning resumes.

## Failure Modes
- Caching conclusions when the underlying conditions have changed (stale cache)
- Memoizing with the wrong key — treating different situations as the same because you matched on surface features
- Over-memoizing: never re-examining old conclusions even when evidence evolves
- Memoizing impure reasoning: if the same inputs can legitimately produce different outputs, caching is dangerous

## Composes With
- **equals**: Equality determines whether a new input matches a cached key
- **compose**: Memoize expensive intermediate steps within a composition chain
- **guard**: Validate that cached results are still applicable before using them

## Antidote
**retry** — When memoized answers become stale, retry forces you to re-derive from scratch rather than trusting the cache.
