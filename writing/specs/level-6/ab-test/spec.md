---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: race
---

# A/B Test — L6 Copywriting Primitive

## Primitive
The system for comparing two variants of copy against a single metric to determine which performs better and by how much, under controlled conditions.

## Role
A/B testing is how copywriting converts from craft to science. It is the mechanism by which the falsification criterion is operationalized: the market decides which copy is better. The A/B test produces knowledge that has no other source — not intuition, not historical performance, not voice-of-customer. It answers the question "which of these two specific versions converts better with this specific audience in this specific context right now." That specificity is its strength and its limitation.

## Properties
- **Single-variable** — each test changes one thing; multiple changes produce unattributable results
- **Statistically valid** — must run to significance; stopping early produces false learnings
- **Hypothesis-driven** — each test is the operationalization of a specific hypothesis about what will perform better and why

## Behavior
```
Form: a hypothesis (this headline will outperform that one because...)
Create: variant A (control) and variant B (treatment)
Run: simultaneously to the same audience, split randomly
Measure: against a single primary metric
Conclude: when statistical significance is reached
Apply: the winner; form the next hypothesis from the result
```

## Interactions
- Composes with: `conversion data` — A/B testing generates conversion data
- Composes with: `headline` — headlines are the highest-leverage, most commonly tested element
- Composes with: `cta` — CTAs are the second most commonly tested element

## Failure Modes
- **Multiple changes** — testing a completely redesigned page vs. the original; no learning about what changed
- **Stopping early** — declaring a winner before statistical significance; false learning
- **Testing without hypothesis** — random changes with no theory; produces results that can't be replicated

## Composes Into
- `conversion-funnel` — testing is performed at each funnel stage
- `brand-voice` — testing can validate which voice expressions convert best

## uncode.it Analog
**race** — A/B test is a race: two variants run simultaneously under identical conditions; the first to achieve the performance threshold wins. `race(variant_A, variant_B, metric_threshold)` → the winner. Unlike a sequential comparison, a race controls for time and context variables.
