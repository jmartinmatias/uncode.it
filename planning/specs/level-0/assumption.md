---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: constant
---

# Assumption — L0 Planning Primitive

## Primitive
A condition held to be true for planning purposes that has not been verified; must be stated explicitly, tracked, and tested against reality as execution proceeds.

## Role
Every plan rests on assumptions. The planner cannot wait for all uncertainty to resolve before committing — so they assume. The danger is not making assumptions; it is making them invisibly. An unstated assumption is a hidden dependency on something that might not be true. When reality violates an unstated assumption, the plan fails and nobody knows why. The discipline of explicit assumption-making transforms a hidden failure mode into a visible risk that can be monitored and managed.

## Properties
- **Explicitness** — an assumption that is not written down is not managed; it is a hidden fragility in the plan
- **Testability** — assumptions should be formulated so they can be confirmed or denied as execution proceeds
- **Criticality gradient** — some assumptions are minor (won't materially affect the plan if wrong); others are load-bearing (the plan collapses if they are wrong)
- **Time-boundedness** — assumptions made at planning time should be reviewed at defined intervals; what was a reasonable assumption at the start may be known to be false by month three
- **Ownership** — each assumption should have an owner responsible for monitoring and reporting if it is violated

## Behavior
```
Given: a plan being drafted
Apply: assumption surfacing — identify every condition being treated as true that has not been verified
Yield: an explicit assumption log with criticality ratings, owners, and review cadence
```

## Interactions
- **uncertainty** — assumptions are the formal instrument for handling uncertainty; they name what is not known but treated as true for planning purposes
- **risk** — when an assumption is wrong, it typically becomes a risk; wrong assumptions are a major source of planning risk
- **assumption-log** — the structure that collects and tracks all assumptions
- **pre-mortem** — the technique that surfaces hidden assumptions by imagining failure
- **assumption-surfacing** — the pattern of making all assumptions explicit before committing

## Failure Modes
- **Hidden assumptions** — the most dangerous failure mode; assumptions that everyone holds but nobody has stated
- **Unreviewed assumptions** — assumptions documented at planning time but never reviewed as execution proceeds; stale assumptions as bad as no assumptions
- **Assumption overload** — so many assumptions that none are actually monitored; the assumption log becomes checkbox compliance rather than a living document
- **False precision in assumptions** — expressing assumptions with false certainty ("we'll have 10 engineers in Q2") when the truth is a range
- **Assumption defensiveness** — treating surfaced assumptions as criticism rather than risk management; this kills the practice

## Composes Into
- **assumption-log** — the structure that collects all plan assumptions
- **risk-register** — risks generated when assumptions are identified as potentially wrong
- **pre-mortem** — the technique that surfaces hidden assumptions through failure imagination
- **assumption-surfacing** — the planning pattern that makes assumptions explicit before commitment

## uncode.it Analog
**constant** — An assumption is a `constant`: a value treated as invariant during execution. Just as a constant in code is something the program cannot and does not check — it simply treats it as true — a planning assumption is something the plan treats as fixed. The difference from a genuine constant is that planning assumptions can be wrong. When they are, the plan breaks in the same way that code breaks when a value assumed to be constant turns out to vary.
