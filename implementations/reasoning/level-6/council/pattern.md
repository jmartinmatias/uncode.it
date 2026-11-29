---
reviewed: 2026-03-27
---

# Council — Reasoning Pattern

## Pattern
Evaluate a piece of reasoning through multiple independent lenses simultaneously, then synthesize their verdicts into a weighted aggregate judgment.

## Structure
```
Given: [a reasoning output that needs quality assessment]
Apply: [evaluate through multiple independent lenses, weight and aggregate their scores]
Yield: [a multi-dimensional quality verdict with per-lens feedback and an overall pass/fail]
```

## When to Use
- When a single evaluation criterion would miss important dimensions of quality
- When you need to balance competing concerns — correctness vs. elegance, thoroughness vs. clarity
- When different stakeholders care about different aspects and all must be represented
- When you want to make implicit quality standards explicit and measurable

## How It Works
1. Define the lenses — independent evaluation perspectives (correctness, clarity, completeness, elegance, practicality)
2. Assign weights — not all lenses matter equally for every context
3. Run each lens independently against the reasoning output, producing a score and feedback
4. Compute the weighted aggregate and compare against the overall threshold
5. Synthesize feedback — highlight which lenses failed and why, or confirm all criteria met

## Example
A proposed strategy is evaluated by the council. Correctness lens (weight 3): "The market data supports the conclusions" — score 0.9. Feasibility lens (weight 2): "The timeline is aggressive but possible" — score 0.7. Completeness lens (weight 2): "Missing competitive response analysis" — score 0.4. Clarity lens (weight 1): "Well-structured and readable" — score 0.85. Weighted aggregate: (0.9x3 + 0.7x2 + 0.4x2 + 0.85x1) / 8 = 0.74. If threshold is 0.7, the strategy passes overall — but the completeness feedback directs attention to the gap.

## Failure Modes
- Lens capture — one lens dominates because its weight is disproportionate to its importance
- False precision — treating subjective quality scores as if they're exact measurements
- Consensus bias — lenses that should disagree converging because they share hidden assumptions
- Missing lenses — the council is blind to a dimension that turns out to be critical

## Composes With
- **factory**: Evaluate factory output through multi-lens quality assessment
- **evolver**: Use council evaluations as the fitness function for evolutionary improvement
- **bug-detector**: Each lens acts as a specialized bug detector for a different quality dimension

## Antidote
**guard** — When the council's nuanced multi-dimensional evaluation is too complex, replace it with a simple binary gate: does this meet the one thing that matters most, yes or no?

## Rules Proved (29 Nov 2026)
Proved in `proofs/lean/Uncode/Level6.lean` (`council_*`) on a model; implementations are tested against them.
- **Ask each judge once.**
- **Keep every mark on the scale, and a judge who cannot mark gives the lowest one.**
- **A judge with no weight does not move the result.**
- **A better mark never turns a pass into a fail.**
- **Name exactly those who found it wanting.**
