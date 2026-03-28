---
reviewed: 2026-03-27
---

# Compose — Reasoning Pattern

## Pattern
Chain two thinking operations so the output of the first becomes the input of the second, building complex reasoning from simple steps.

## Structure
```
Given: [two reasoning operations, A and B]
Apply: [feed the result of A into B]
Yield: [a single combined reasoning operation that does both]
```

## When to Use
- When a problem requires multiple thinking steps applied in sequence
- When building a reusable reasoning chain from smaller, proven steps
- When you realize that "understand, then evaluate" is itself a composition
- When constructing arguments where each premise feeds the next

## How It Works
1. Identify two distinct reasoning steps that can be performed sequentially
2. Ensure the output of step A is a valid input for step B
3. Combine them into a single operation: "do A, then do B on the result"
4. The composed operation can itself be composed further

## Example
Deciding whether to accept a job offer. Step A: "List what I value in a career" yields priorities. Step B: "Score this offer against priorities" yields a rating. Composing A and B gives a single operation: "Evaluate this job offer against my values." Neither step alone produces a decision; their composition does.

## Failure Modes
- Composing steps whose types don't match (the output of A doesn't make sense as input to B)
- Creating chains so long that you lose track of what feeds into what
- Assuming composition order doesn't matter (it almost always does)
- Forgetting that each step must be sound independently before composition can be trusted

## Composes With
- **identity**: The neutral element — composing any step with identity gives you the original step
- **pipe**: The N-ary version — compose generalizes to chaining many steps
- **partial**: Fix part of a reasoning step before composing it with the next

## Antidote
**split** — When sequential composition creates tunnel vision, split forces you to apply multiple perspectives to the same input simultaneously rather than funneling through a single chain.
