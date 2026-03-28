---
reviewed: 2026-03-28
level: L5
type: plan-type
uncode_analog: capacity allocation matrix across concurrent processes
---

# Resource Plan — L5 Planning Primitive

## Primitive
Who does what when; the mapping of headcount, skills, and capacity to demand over time; the plan that prevents overallocation, identifies skill gaps, and makes staffing needs visible before they become crises.

## Role
The resource plan makes the human and material requirements of the work visible. Without a resource plan, projects compete for resources in informal, often invisible ways — the most politically connected project wins, not the most strategically important. The resource plan surfaces resource demand from all work, maps it against available supply, and reveals where demand exceeds supply early enough for action. The resource plan is the foundation for hiring decisions, contractor engagements, training investments, and project prioritization.

## Properties
- **Demand-supply matching** — the resource plan shows where demand (from projects and operations) meets supply (available headcount and budget)
- **Skill dimension** — resource plans must account for skill requirements, not just headcount; ten generalists cannot substitute for one specialist
- **Time dimension** — resource plans show demand and supply over time; peaks and troughs are visible
- **Portfolio scope** — resource plans span all work in the portfolio; single-project resource plans miss the contention between projects
- **Commitment-based** — resource plans should reflect committed work, not aspirational backlogs; over-scoped resource plans are misleading

## Behavior
```
Given: a portfolio of projects and ongoing operations with resource requirements
Apply: demand aggregation across all work, comparison against available supply by skill category and time period
Yield: a resource plan that shows allocation, identifies overallocation peaks, surfaces skill gaps, and informs hiring and prioritization decisions
```

## Interactions
- **resource** — the resource atom; the resource plan is the structure that manages all resource atoms across the portfolio
- **capacity-planning** — the resource plan is the primary input to capacity planning
- **assign** — Assign depletes the resource pool that the resource plan tracks
- **portfolio-planning** — portfolio prioritization is constrained by the resource plan
- **budget** — the resource plan is the people-and-materials dimension of the budget

## Failure Modes
- **Single-project planning** — creating resource plans per project without a cross-project view; misses contention
- **Optimistic supply** — planning at 100% utilization; no room for overhead, unplanned work, or learning
- **Skill-blind planning** — planning headcount without skill requirements; produces resource plans that cannot be executed
- **Static resource plan** — creating a resource plan at the beginning of the year and not updating it as priorities change
- **Demand without commitment** — including speculative work in resource demand; inflates apparent demand and distorts planning

## Composes Into
- **capacity-planning** — the resource plan provides the detailed view that capacity planning aggregates
- **portfolio-planning** — portfolio priorities are limited by the resource plan's supply constraints
- **integrated-planning-cycle** — resource planning is a required step in the planning cycle
- **budget** — the resource plan drives the headcount component of the budget

## uncode.it Analog
**capacity allocation matrix across concurrent processes** — The resource plan is a capacity allocation matrix: which processes have how much of which resources allocated to them, across time. Just as a resource manager in an operating system tracks which processes have been allocated memory, CPU, and I/O bandwidth over time, a resource plan tracks which projects and operations have been allocated people, budget, and infrastructure over the planning period.
