---
reviewed: 2026-03-27
---

# Equals — Reasoning Pattern

## Pattern
Determine whether two things are structurally the same — not just superficially similar, but equivalent in substance.

## Structure
```
Given: [two claims, models, plans, or values]
Apply: [test for structural equivalence]
Yield: [true if they are the same in substance; false if they differ]
```

## When to Use
- When checking if two arguments are actually saying the same thing in different words
- When verifying that a paraphrase preserves meaning
- When detecting redundancy — are these two proposals secretly identical?
- When testing whether a change actually changed anything meaningful

## How It Works
1. Define what "sameness" means in this context (surface form? deep structure? practical effect?)
2. Compare at the appropriate level of depth
3. For shallow equality: do they look the same?
4. For deep equality: if you followed every implication, would they lead to the same outcomes?

## Example
Two team members propose solutions. Solution A: "Add a cache layer in front of the database." Solution B: "Store frequently accessed query results in memory." Surface forms differ, but deep equals reveals: these are the same proposal. Recognizing this prevents a false debate and lets the team focus on implementation details rather than choosing between non-alternatives.

## Failure Modes
- Confusing surface similarity with deep equivalence (same words, different meanings)
- Confusing surface difference with deep difference (different words, same meaning)
- Not specifying the depth of comparison — "equal how?"
- Treating near-equals as exact equals, losing important nuances

## Composes With
- **not**: "These are NOT equal" is the starting point for identifying meaningful differences
- **compare**: Equality is the special case where comparison returns "same"
- **guard**: Use equality checks as preconditions ("ensure the input matches the expected format")

## Antidote
**compare** — When equals gives you only a binary yes/no, compare reveals the degree and direction of difference.
