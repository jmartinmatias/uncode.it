---
reviewed: 2026-03-27
---

# Partial — Reasoning Pattern

## Pattern
Fix some known factors of a decision upfront, creating a simpler, specialized version of the original problem.

## Structure
```
Given: [a multi-factor decision + some factors already known]
Apply: [lock in the known factors]
Yield: [a simpler decision that only requires the remaining unknowns]
```

## When to Use
- When some variables are already determined and you want to stop re-evaluating them
- When creating specialized versions of general frameworks ("our company's hiring process" = general hiring + our values fixed)
- When delegating: give someone a pre-scoped problem with some factors already decided
- When reducing cognitive load by separating "what's settled" from "what's open"

## How It Works
1. Identify which factors of the decision are already known or decided
2. Lock those in — they no longer need evaluation
3. What remains is a simpler, more focused decision
4. The simplified version can be applied to different remaining inputs

## Example
You're planning team events. The general decision: "What activity, for how many people, at what budget, on which day?" You've already decided: budget is $500 and it must be on a Friday. Partial application yields: "What activity for how many people on a Friday under $500?" Two factors are gone. The problem is now much more tractable.

## Failure Modes
- Fixing the wrong factors — locking in assumptions that should remain open
- Premature commitment: treating partially applied decisions as final
- Forgetting what was fixed — the hidden assumptions become invisible over time
- Over-constraining: fixing so many factors that the remaining decision is trivial or impossible

## Composes With
- **curry**: Curry restructures; partial fills in specific positions
- **compose**: Partially applied reasoning steps chain well
- **constant**: The extreme case — all factors fixed, always returns the same answer

## Antidote
**flip** — When partial has locked in factors in the wrong order, flip lets you reconsider which factors should be fixed vs. free.
