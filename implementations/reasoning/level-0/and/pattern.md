---
reviewed: 2026-03-27
---

# And — Reasoning Pattern

## Pattern
Require that multiple conditions all hold simultaneously before accepting a conclusion.

## Structure
```
Given: [two or more conditions, criteria, or claims]
Apply: [check that ALL are true together]
Yield: [acceptance only if every condition is satisfied; rejection if any fails]
```

## When to Use
- When a decision requires multiple criteria to be met (e.g., hiring: skilled AND available AND within budget)
- When combining evidence: a diagnosis is supported only if all symptoms are present
- When constructing compound validation rules
- When tightening loose criteria to reduce false positives

## How It Works
1. List all conditions that must hold
2. Evaluate each independently
3. If any condition fails, stop — the conjunction is false
4. Only when all conditions pass do you proceed

## Example
Deciding to launch a product: the market research is positive AND the engineering team is ready AND legal has signed off. If any one of these is false, you do not launch. The "and" pattern prevents you from rationalizing away a failed condition because the others look good.

## Failure Modes
- Treating "and" as "or" under pressure — "Two out of three is close enough"
- Listing so many conditions that nothing ever passes (analysis paralysis)
- Failing to evaluate conditions independently, letting a strong "yes" on one bias your judgment on another
- Not short-circuiting: wasting effort evaluating later conditions when an early one already fails

## Composes With
- **or**: Together they form complete boolean reasoning
- **not**: Negate individual conditions within a conjunction
- **guard**: And is the natural structure of precondition checks
- **select**: Use compound and-conditions as case matchers

## Antidote
**or** — When "and" makes requirements impossibly strict, "or" relaxes them by accepting any sufficient condition.
