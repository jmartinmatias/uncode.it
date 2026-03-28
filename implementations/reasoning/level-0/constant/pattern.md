---
reviewed: 2026-03-27
---

# Constant — Reasoning Pattern

## Pattern
Hold a fixed conclusion, value, or principle regardless of what input or argument is presented.

## Structure
```
Given: [a fixed value, principle, or non-negotiable]
Apply: [present any input, context, or argument]
Yield: [the same fixed value — unchanged by the input]
```

## When to Use
- When certain principles are non-negotiable regardless of circumstances (ethical baselines, safety rules)
- When providing default answers where no context-specific response exists
- When defining constants in reasoning: "No matter what, we ship on Friday"
- When anchoring a discussion to prevent scope drift

## How It Works
1. Establish the fixed value or principle
2. Recognize that incoming arguments, however compelling, do not change this value
3. Return the constant regardless of input
4. The power is in what gets ignored, not what gets processed

## Example
A safety engineer's principle: "No untested code goes to production." A manager argues the deadline is critical, a developer says the change is trivial, a customer is threatening to leave. The constant holds: no untested code goes to production. The input varied wildly; the output never changed. That's the point.

## Failure Modes
- Rigidity masquerading as principle — refusing to update beliefs that should be updatable
- Using constant to avoid the discomfort of genuine reasoning
- Confusing "I have decided" with "this is necessarily true"
- Applying constant when the situation genuinely calls for context-sensitivity

## Composes With
- **if-then**: Use constant as the else-branch — "If special case, adapt; otherwise, default"
- **fallback**: Constant is the ultimate fallback when all adaptive strategies fail
- **guard**: Constants define the boundary conditions that must never be violated

## Antidote
**apply** — When constants become unexamined dogma, apply forces you to test the principle against concrete situations and see if it still holds.
