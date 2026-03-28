---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: aggregate from implementation to interface
---

# Bottom-Up Planning — L4 Planning Primitive

## Primitive
Aggregate team-level estimates and capabilities into a plan; produces higher-fidelity estimates and operational realism, but risks losing strategic alignment unless connected to top-down direction.

## Role
Bottom-up planning grounds plans in operational reality. The people who will do the work estimate what it will actually take. The estimates aggregate into a realistic picture of what the organization can achieve in the planning period. The risk is the mirror of top-down: bottom-up planning may be hyper-accurate about individual tasks while losing sight of strategic direction. Teams optimize for what they are good at rather than what the strategy requires. The combination of top-down direction and bottom-up estimation is stronger than either alone.

## Properties
- **Estimate accuracy** — bottom-up estimates from the people doing the work are more accurate than top-down estimates from those who are not
- **Local knowledge incorporation** — teams know their own constraints, capabilities, and historical velocity; this knowledge improves estimates
- **Aggregation challenge** — aggregating bottom-up estimates to the strategic level is technically challenging; effort must be aligned to strategic priorities
- **Sandbagging risk** — teams may build in buffer by inflating estimates; bottom-up estimates have a downward bias in commitment
- **Strategic disconnect** — without top-down context, teams may estimate the wrong work accurately

## Behavior
```
Given: top-down strategic goals (or starting from scratch) and team-level capacity knowledge
Apply: estimation from the bottom — teams estimate their work and aggregate upward to produce a total plan
Yield: a plan with high estimation fidelity grounded in the people who will execute it
```

## Interactions
- **top-down-planning** — bottom-up planning complements top-down; together they produce strategic alignment with operational fidelity
- **estimate** — bottom-up planning is built on the Estimate operation applied by the people doing the work
- **capacity-planning** — bottom-up planning surfaces real capacity constraints that top-down ignores
- **participatory-planning** — bottom-up planning is the planning pattern most aligned with participatory principles

## Failure Modes
- **Strategic drift** — teams estimate what they would like to do, not what strategy requires
- **Sandbagging** — teams build in excessive buffer to avoid being held to uncomfortable commitments
- **Aggregation paralysis** — difficulty summing bottom-up estimates to the strategic level without a common structure
- **Process bottleneck** — bottom-up planning is slow; involving every team in detailed estimation delays plan creation
- **Local optimization** — teams optimize for local efficiency without considering systemic effects on other teams

## Composes Into
- **resource-plan** — bottom-up planning produces the most accurate resource plans
- **capacity-planning** — bottom-up capacity assessment is the foundation of organizational capacity planning
- **participatory-planning** — bottom-up planning is the structural form of participatory planning
- **project-plan** — project estimates that originate bottom-up are more reliable than those set top-down

## uncode.it Analog
**aggregate from implementation to implementation** — Bottom-up planning aggregates from implementation (tasks, team estimates) to interface (strategic totals): the plan is built up from what the code actually does, not from what the API says it should do. Just as profiling a system from the bottom up reveals where time and memory are actually spent rather than where they were expected to be spent, bottom-up planning reveals what the work actually requires rather than what leadership imagined.
