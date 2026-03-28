---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: lazy evaluation with progressive materialization
---

# Rolling Wave — L3 Planning Primitive

## Primitive
Plan near-term work in full detail and future work at outline level; advance the detail horizon as time passes and information accumulates; manage uncertainty honestly rather than pretending to know what you don't know.

## Role
Rolling wave acknowledges the fundamental epistemological constraint of planning: information about the future improves as the future approaches. Planning quarter-four work in detail during quarter one is waste — the detail will be wrong by quarter four. Rolling wave establishes different levels of planning fidelity for different time horizons: next two weeks at task level, next quarter at milestone level, next year at initiative level. As time passes and Q2 approaches, Q2 work is progressively detailed to task level.

## Properties
- **Tiered fidelity** — near-term work: fully detailed with tasks, estimates, assignments; mid-term: milestone and deliverable level; long-term: objective and initiative level
- **Advancing horizon** — as the near-term horizon passes, the next period is progressively detailed; the wave rolls forward
- **Information-gated detail** — detail is added only when sufficient information is available to make it meaningful; premature detail is waste
- **Explicit uncertainty representation** — distant work is represented as uncertain by design; rolling wave makes uncertainty visible
- **Re-planning cadence** — rolling wave requires a defined cadence for advancing the detail horizon; typically each sprint adds the next sprint's detail

## Behavior
```
Given: a project with a long horizon and high uncertainty about future work
Apply: tiered planning — detail the first horizon fully, outline the second, sketch the third; advance detail as each horizon approaches
Yield: a continuously detailed near-term plan with progressively less detail further out; revised at defined intervals
```

## Interactions
- **horizon** — rolling wave is the operational technique for managing multiple nested horizons
- **estimate** — rolling wave delays detailed estimation until the work is close enough for accurate estimates
- **defer** — work too far out to plan in detail is deferred; rolling wave formalizes this deferral by horizon
- **adaptive-planning** — rolling wave is the scheduling technique most aligned with adaptive planning principles
- **integrated-planning-cycle** — rolling wave requires a planning cadence to advance the detail horizon

## Failure Modes
- **Premature detail** — fighting the technique by demanding detailed plans for work six months out; wastes effort and creates false confidence
- **Detail stagnation** — failing to advance the detail horizon on schedule; near-term work starts without adequate planning
- **Uniform fidelity** — applying the same planning level to all horizons; either over-planning the far term or under-planning the near term
- **No mechanism for horizon advance** — planning the near-term in detail but never establishing when and how mid-term work will be detailed
- **Horizon collapse** — reducing the near-term horizon to the current sprint without any mid- or long-term context

## Composes Into
- **project-plan** — rolling wave is the planning technique for long-horizon projects with high uncertainty
- **adaptive-planning** — rolling wave is the scheduling complement to adaptive planning
- **integrated-planning-cycle** — rolling wave operates within the planning cycle cadence
- **backlog** — the rolling wave's future horizons are populated from the backlog

## uncode.it Analog
**lazy evaluation with progressive materialization** — Rolling wave is lazy evaluation: instead of eagerly computing all details upfront, it defers computation until the result is actually needed. Just as lazy evaluation produces a value only when it is required for execution, rolling wave produces detailed task plans only when the time horizon makes those tasks actionable. The result is the same detail when it matters, without the waste of computing it before it is needed.
