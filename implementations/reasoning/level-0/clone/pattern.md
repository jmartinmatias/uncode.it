---
reviewed: 2026-03-27
---

# Clone — Reasoning Pattern

## Pattern
Create an independent copy of a line of reasoning so you can modify or test it without contaminating the original.

## Structure
```
Given: [an established line of reasoning, plan, or mental model]
Apply: [duplicate it into an independent copy]
Yield: [two independent versions — the original preserved, the copy available for experimentation]
```

## When to Use
- When you want to explore a "what if" without losing your current position
- When stress-testing: modify assumptions in the copy while keeping the original intact
- When two people need to work from the same starting point but diverge independently
- When you need to compare "before and after" a change in reasoning

## How It Works
1. Capture the current state of your reasoning fully — all assumptions, conclusions, evidence
2. Create a complete independent copy
3. Modify the copy freely — change assumptions, add new evidence, alter conclusions
4. The original remains untouched for comparison or fallback

## Example
Your team has a product strategy. Before the quarterly review, you clone it. On the copy, you explore: "What if we dropped Feature X and doubled down on Feature Y?" You model the consequences freely. If the exploration fails, the original strategy is untouched. If it succeeds, you now have two strategies to compare side by side.

## Failure Modes
- Shallow copying: duplicating the conclusion but not the underlying assumptions, so changes to shared assumptions corrupt both
- Forgetting which version is the original and which is the copy
- Never modifying the copy — cloning without experimenting defeats the purpose
- Proliferating copies without tracking them, creating confusion

## Composes With
- **not**: Clone your reasoning, then negate a key assumption in the copy to test robustness
- **compare**: After modifying the clone, compare it against the original
- **split**: Clone naturally enables parallel exploration of alternatives

## Antidote
**reduce** — When cloning creates too many parallel versions, reduce consolidates them back into a single coherent position.
