---
reviewed: 2026-11-22
---

# Converge — Reasoning Pattern

## Pattern
Look at one thing two ways, then put the two answers together.

## Structure
```
Given: [one subject]
Apply: [view 1 to the subject] and [view 2 to the same subject]
Yield: [the two answers combined into one judgement]
```

## When to Use
- When one measure misleads alone: cost and benefit of the same plan, speed and accuracy of the same model
- When a judgement needs a ratio or a comparison: share of revenue = converge(divide, revenue of X, total revenue)
- When checking a range: is it above the floor and below the ceiling

## How It Works
1. Fix the subject so both views see exactly the same thing
2. Apply each view on its own, without letting one colour the other
3. Combine the two answers by a rule chosen before looking at them

## Example
Hiring: the same candidate is assessed by a technical interview and by a reference call. Each is read on its own, then combined: strong on both means yes, strong on one means a second interview, weak on both means no.

## Failure Modes
- The two views see different subjects (a different version of the plan, a different period)
- The combining rule is chosen after seeing the answers, to reach a wanted result
- One view is applied twice under two names, so the "two views" are one

## Composes With
- **identity**: converge(combine, identity, view) weighs the subject itself against one view of it
- **pair**: converge(pair, f, g) keeps both answers side by side when no rule combines them yet
