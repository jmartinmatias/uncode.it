---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: nested scope hierarchy with inheritance
---

# Planning Horizon Cascade — L4 Planning Primitive

## Primitive
Strategic plan (3–5yr) → operational plan (1yr) → tactical plan (quarter) → sprint (2 weeks); each level derives from and constrains the next; the pattern that connects vision to daily work.

## Role
The planning horizon cascade is the architecture of planning coherence. Without it, organizations have disconnected plans at different levels: a strategy that nobody operationalizes, tactical plans that are not aligned to strategy, and daily work that serves neither. The cascade ensures that every level of planning both constrains and derives from the levels around it: strategy sets the boundaries within which operational planning occurs; operational planning sets the context for tactical choices; tactical choices determine what gets worked on this sprint.

## Properties
- **Bidirectional constraint** — each level constrains the level below (direction, scope) and is informed by the level above (strategic context)
- **Increasing granularity** — detail increases as horizon decreases; 5-year plans are at initiative level, 2-week sprints are at task level
- **Increasing update frequency** — short-horizon plans update frequently; long-horizon plans update rarely
- **Consistency requirement** — plans at adjacent levels must be consistent; tactical plans that contradict strategic plans indicate a breakdown
- **Translation discipline** — converting strategic intent to operational goals to tactical tasks requires explicit translation; it does not happen automatically

## Behavior
```
Given: a strategic goal at the multi-year level
Apply: cascade — decompose to 1-year operational goals, decompose to quarterly tactical goals, decompose to sprint tasks
Yield: a coherent planning hierarchy where every sprint task traces to an annual goal which traces to a strategic objective
```

## Interactions
- **horizon** — the cascade connects multiple horizons into a coherent system
- **OKRs** — OKR cascades from company to team to individual are a common implementation of this pattern
- **rolling-wave** — rolling wave operates within the horizon cascade, detailing the next horizon as it approaches
- **top-down-planning** — the cascade is the top-down planning pattern formalized into a multi-level hierarchy
- **integrated-planning-cycle** — the integrated planning cycle is the organizational rhythm that keeps the cascade current

## Failure Modes
- **Broken cascade** — strategy exists and sprints exist but nothing connects them; teams work hard on things that don't advance strategic goals
- **One-level planning** — organizations that plan only at one level (annual operational or tactical sprints) with no connection to other levels
- **Cascade rigidity** — lower levels cannot push back on higher levels when strategic goals prove operationally infeasible
- **Update frequency mismatch** — tactical plans update weekly while strategic plans update yearly with no mechanism for propagating tactical learning upward
- **Translation loss** — strategic intent is diluted as it cascades down; by the time it becomes sprint tasks, the original purpose is unrecognizable

## Composes Into
- **integrated-planning-cycle** — the cascade is sustained by the integrated planning cycle
- **strategic-plan** — the top of the cascade
- **operational-plan** — the second level
- **product-roadmap** — often operates as a mid-level cascade connecting strategy to sprint

## uncode.it Analog
**nested scope hierarchy with inheritance** — The horizon cascade is a nested scope hierarchy: each level inherits constraints and direction from the level above and provides context for the level below. Just as nested scopes in a program inherit variables from outer scopes while defining new local scopes, the planning cascade inherits strategic direction from the level above while defining the tactical scope for the level below.
