---
reviewed: 2026-03-27
---

# Or — Reasoning Pattern

## Pattern
Accept a conclusion if at least one of several sufficient conditions holds.

## Structure
```
Given: [two or more conditions, criteria, or alternative explanations]
Apply: [check if ANY is true]
Yield: [acceptance if at least one condition is satisfied; rejection only if all fail]
```

## When to Use
- When there are multiple valid paths to the same conclusion
- When brainstorming: any promising idea is worth pursuing
- When defining eligibility with alternative qualifications
- When constructing fault-tolerant criteria — one supporting argument is enough

## How It Works
1. List all sufficient conditions or alternative explanations
2. Evaluate each in turn
3. As soon as one is satisfied, accept — no need to check the rest
4. Only if all fail do you reject

## Example
Explaining why a server crashed: it could be a memory leak OR a traffic spike OR a bad deployment. You investigate the first plausible cause. If the memory graphs are normal, you check traffic. You find a traffic spike — that's sufficient. You don't need all three to be true; one explanation suffices.

## Failure Modes
- Stopping at the first "true" without checking if a better explanation exists (satisficing)
- Treating "or" as "and" — requiring multiple justifications when one genuine one is enough
- Inclusive vs. exclusive confusion: not clarifying whether multiple conditions can be true simultaneously
- Using "or" to dodge rigor — "It could be X or Y" without committing to investigate either

## Composes With
- **and**: Together they form complete boolean reasoning
- **not**: Negate individual alternatives to narrow the field
- **fallback**: Or is the logical structure behind trying alternatives in sequence
- **select**: Each "or" branch can map to a different action

## Antidote
**and** — When "or" produces too many loosely justified conclusions, "and" forces you to require convergent evidence.
