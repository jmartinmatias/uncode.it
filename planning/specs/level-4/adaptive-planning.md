---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: feedback loop with short iteration cycles
---

# Adaptive Planning — L4 Planning Primitive

## Primitive
Embrace change as a normal condition; plan in short cycles with frequent revision; treat the plan as a hypothesis to be tested by execution rather than a contract to be executed.

## Role
Adaptive planning is the response to environments where the rate of change exceeds the reliability of long-term plans. Where traditional planning assumes the future is predictable enough to warrant detailed long-term plans, adaptive planning assumes the future is uncertain enough that frequent replanning is more effective than accurate initial planning. Agile software development operationalized this insight: two-week sprints with retrospectives and replanning outperform month-long waterfall phases in uncertain environments.

## Properties
- **Short cycle length** — planning cycles are short (1-4 weeks); long enough to accomplish meaningful work, short enough to course-correct before large investments are made on incorrect assumptions
- **Plan-as-hypothesis** — each plan is explicitly a hypothesis about what will produce value; execution tests the hypothesis
- **Retrospective-driven revision** — revision is not triggered by exceptions but by a scheduled retrospective; replanning is routine, not reactive
- **Scope flexibility** — adaptive planning accepts scope changes between cycles; what is done in the next cycle is not decided at project start
- **Stakeholder involvement** — adaptive planning requires frequent stakeholder review to reprioritize based on learning

## Behavior
```
Given: a complex, uncertain problem where requirements and conditions are expected to change
Apply: short cycle planning — plan one cycle in detail, execute, learn, reprioritize, plan the next cycle
Yield: continuous delivery of incrementally valuable work with continuously updated direction
```

## Interactions
- **rolling-wave** — rolling wave is the scheduling technique most compatible with adaptive planning
- **backlog** — adaptive planning relies on a well-maintained, continuously prioritized backlog
- **revise** — revision is built into the adaptive planning cycle as a scheduled, expected event
- **waterfall-to-agile** — adaptive planning is the target of this evolution pattern
- **plan-as-hypothesis** — adaptive planning operationalizes this philosophy

## Failure Modes
- **Scope creep legitimization** — using adaptive planning as justification for unlimited scope changes without evaluating cost
- **Anti-planning** — claiming adaptive planning while doing no planning at all; "we're agile" as an excuse for chaos
- **Short-termism** — planning so adaptively that long-term investments requiring multi-period commitment are never made
- **Continuous disruption** — replanning so frequently that teams cannot develop momentum in any direction
- **False agility** — using agile ceremonies without the underlying adaptive mindset; standups and sprints without genuine responsiveness to learning

## Composes Into
- **product-roadmap** — product roadmaps structured as rolling adaptive planning cycles
- **integrated-planning-cycle** — adaptive planning is a short-cycle implementation of the integrated planning cycle
- **waterfall-to-agile** — the evolution pattern toward adaptive planning
- **continuous-planning** — the evolution pattern that extends adaptive planning across the entire organization

## uncode.it Analog
**feedback loop with short iteration cycles** — Adaptive planning is a feedback loop: plan → execute → observe → adapt → plan. Just as control systems use short feedback cycles to maintain stability in the face of disturbances, adaptive planning uses short planning cycles to maintain alignment in the face of environmental change. The shorter the feedback cycle, the faster the correction — and the less distance the system travels in the wrong direction before course-correcting.
