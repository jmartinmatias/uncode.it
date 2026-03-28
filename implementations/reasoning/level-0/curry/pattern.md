---
reviewed: 2026-03-27
---

# Curry — Reasoning Pattern

## Pattern
Transform a complex multi-factor decision into a sequence of simpler, single-factor decisions that can be made one at a time.

## Structure
```
Given: [a decision requiring multiple inputs/factors]
Apply: [restructure so each factor is considered independently, in sequence]
Yield: [a chain of simpler decisions, each building on the last]
```

## When to Use
- When a decision feels overwhelming because too many factors are in play at once
- When you want to make reusable reasoning templates by fixing early factors
- When teaching: break a complex judgment into learnable steps
- When the same first few factors apply across many decisions (e.g., "given our budget" is always the same)

## How It Works
1. Identify all the factors the decision depends on
2. Order them from most stable/general to most variable/specific
3. Fix the first factor and ask: "Given this, what remains to be decided?"
4. Repeat until each factor has been addressed in turn
5. The final factor resolves the entire decision

## Example
Choosing a restaurant: you need to consider cuisine, budget, location, and group size. Curried: "We want Italian" (fixes cuisine). "Under $30 per person" (fixes budget). "Within walking distance" (fixes location). Now the only remaining question is "which Italian place under $30, walking distance, fits 6 people?" — a much simpler lookup.

## Failure Modes
- Ordering factors poorly — fixing a volatile factor first creates rigid conclusions that break when it changes
- Over-currying: breaking things into so many steps that you lose the gestalt
- Assuming factor independence when factors are actually correlated
- Forgetting that the order of consideration affects the conclusion

## Composes With
- **partial**: Curry restructures the decision; partial fixes specific factors within it
- **compose**: Curried decisions chain naturally into pipelines
- **apply**: Once all factors are fixed, apply produces the final result

## Antidote
**split** — When currying creates a narrow sequential funnel, split reminds you to evaluate all factors in parallel to see interactions curry might miss.
