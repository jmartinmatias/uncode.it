---
reviewed: 2026-11-24
---

# List — Reasoning Pattern

## Pattern
Accumulating related items into an ordered, immutable collection where adding doesn't destroy what came before.

## Structure
```
Given: A growing set of related observations, arguments, or items
Apply: Build an immutable ordered collection by prepending new items, preserving history
Yield: A complete, ordered record where nothing is lost and structure is shared efficiently
```

## When to Use
- When you need to collect related items while preserving order and history
- When you want to build up conclusions incrementally without mutating earlier work
- When different branches of reasoning share common prefixes (structural sharing)
- When you need to process a collection with map, filter, and fold operations

## How It Works
1. Start with an empty list (nil)
2. Prepend each new item to the front (cons) — this is the natural, efficient operation
3. Process the list: map to transform, filter to select, fold to summarize
4. Append lists to combine collections from different sources
5. Because lists are immutable, you can always go back to any earlier version

## Example
You're building a case for a recommendation. Each piece of evidence is added to your list.

1. Start: nil (empty case)
2. cons("Market research shows 30% growth", nil) — one piece of evidence
3. cons("Three competitors exited the space", previous) — two pieces now; the first is still intact
4. You share this list with a colleague who adds their own evidence by prepending to your list — structural sharing means your original list is untouched.
5. fold the complete list into a summary: "Based on 7 pieces of evidence, the recommendation is to proceed."
6. filter for only financial evidence to present to the CFO — the full list still exists for others.

## Failure Modes
- Mutation: modifying a list that others are referencing, breaking their view of the data
- Wrong operation: using append (expensive) when prepend would work, or vice versa
- Unbounded growth: adding to a list without ever consuming or summarizing it
- Over-structuring: using a list when a simple count or summary would suffice

## Composes With
- **Map** — Transform every element in the list
- **Filter** — Keep only elements matching criteria
- **Reduce/Fold** — Collapse a list into a single conclusion
- **Option** — Lists of optional values; filtering None gives only the present values
- **Result** — Lists of results; partition into successes and failures

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`list_*`) about a model; implementations are tested against them.
- **Adding to the front never disturbs what was there.** The old list is still the old list.
- **Joining lists keeps each one whole and in order**, and it does not matter how you group three of them.
- **Turning a list round twice gives it back.**
- **Working through two joined lists is working through the first, then carrying on through the second.**
- **Two lists are the same only if they are the same length and agree item by item.**

## Antidote
Lists preserve everything, which can be a liability. If you're accumulating endlessly without ever folding into a conclusion, the list becomes an excuse to defer judgment. At some point, fold the list into a decision and move on. Accumulation is not analysis.
