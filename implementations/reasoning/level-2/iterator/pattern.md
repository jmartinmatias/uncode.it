---
reviewed: 2026-11-24
---

# Iterator — Reasoning Pattern

## Pattern
Stepping through a collection systematically — maintaining your position, never skipping, never repeating, able to pause and resume.

## Structure
```
Given: A collection of items that need to be examined or processed in order
Apply: Maintain a cursor that advances one item at a time, with the ability to check if more remain
Yield: Complete, orderly traversal without losing your place or missing elements
```

## When to Use
- When you need to examine every item in a set methodically
- When you need to pause mid-traversal and resume later
- When different traversal strategies (filter, map, take) need to compose
- When the collection is too large to process all at once but you need to visit each element

## How It Works
1. Initialize: place your cursor at the beginning of the collection
2. Check: is there a next element? (hasNext)
3. Advance: move to the next element and examine it (next)
4. Process: apply whatever operation is needed
5. Repeat or stop: continue until no more elements or your condition is met
6. Reset if needed: go back to the beginning for another pass

## Example
You're a detective reviewing evidence in a case file with 200 items.

- You start at item 1 and work forward systematically.
- At item 47, you get called away. Your cursor stays at 47.
- When you return, you pick up at item 48 — no re-reading, no skipping.
- You apply filters as you go: "skip all items that are duplicate witness statements" (filter).
- You transform each relevant item into a summary for your case board (map).
- After item 130, you realize you have enough evidence. You stop (take) without reviewing 131-200.
- Later, you reset and iterate again, this time only looking for forensic evidence (different filter, same collection).

## Failure Modes
- Skipping elements: advancing without processing, creating gaps in your analysis
- Infinite iteration: iterating over something that keeps growing without a termination condition
- Failing to reset: assuming you're at the beginning when you're mid-traversal
- Over-iteration: iterating when random access would be more efficient (you don't always need to go in order)

## Composes With
- **Filter** — Create an iterator that skips non-matching elements
- **Map** — Create an iterator that transforms each element
- **Reduce** — Consume the iterator into a cumulative result
- **Stream** — Iterators over lazy/infinite sources become streams
- **Batch** — Group iterator output into chunks for batch processing

## Rules Proved (24 Nov 2026)
Proved in `proofs/lean/Uncode/Level2.lean` (`iterator_*`) about a model; implementations are tested against them.
- **"Is there more?" and "give me the next" never disagree.**
- **One at a time, in order, none skipped.**
- **Starting over really starts over**, wherever you had got to.
- **"The first n" and "all but the first n" together are everything**, with nothing counted twice.
- **Changing things and then selecting is not the same as selecting and then changing**, unless the selection cannot see the change.

## Antidote
Iterator-thinking is sequential and ordered. If your problem benefits from random access, parallel processing, or seeing the whole collection at once (pattern recognition across all elements), forcing an iterator approach creates unnecessary constraints. Not everything needs to be traversed linearly.
