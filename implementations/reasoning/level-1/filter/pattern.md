---
reviewed: 2026-11-23
---

# Filter — Reasoning Pattern

## Pattern
Keep only the items that satisfy a criterion, discarding the rest.

## Structure
```
Given: [a collection of items + a criterion for inclusion]
Apply: [test each item against the criterion]
Yield: [a smaller collection containing only items that passed]
```

## When to Use
- When you have more information than you need and must focus on what's relevant
- When separating signal from noise
- When applying inclusion/exclusion criteria to a set of options
- When narrowing a broad search to a manageable set

## How It Works
1. Define the criterion: what makes an item worth keeping?
2. Test each item against the criterion independently
3. Keep items that pass; discard items that fail
4. The output preserves the order and identity of kept items — nothing is changed, only removed

## Example
You're researching solutions to a performance problem. You find 30 articles. Filter criterion: "Is this about our specific tech stack?" After filtering, 8 articles remain. You haven't changed any article — you've just narrowed your attention to the relevant subset. The 22 discarded articles aren't wrong; they're just not relevant right now.

## Failure Modes
- Filtering on the wrong criterion — optimizing for relevance when you should filter for quality
- Over-filtering: criteria so strict that nothing passes (empty set)
- Under-filtering: criteria so loose that everything passes (no reduction)
- Not realizing that the discarded items might contain valuable outliers (use not(filter) to check)

## Composes With
- **not**: Invert the filter to see what you're discarding — often reveals blind spots
- **map**: Filter first, then transform the survivors
- **reduce**: Filter to the relevant subset, then aggregate
- **guard**: Filter is guard applied to collections rather than single values

## Rules Proved (23 Nov 2026)
Proved in `proofs/lean/Uncode/Level1.lean` on a model; implementations are tested against them.
- **Nothing is invented and the order is kept.** The result is the collection with items left out.
- **Everything kept passes the test, and everything that passes is kept.** Be clear what "passes" means before you start: an empty answer may or may not count.
- **Each item is judged exactly once.** A test that remembers what it has seen (keep the first of each) depends on this.
- **Filtering twice with the same test is filtering once; two tests in a row are one test that asks for both.**

## Antidote
**merge** — When filtering has narrowed your view too aggressively, merge brings discarded perspectives back into consideration.
