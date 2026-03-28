---
reviewed: 2026-03-28
level: L5
type: plan-type
uncode_analog: top-level configuration that constrains all sub-processes
---

# Strategic Plan — L5 Planning Primitive

## Primitive
A 3–5 year directional plan that defines goals, major initiatives, and resource allocation priorities; sets the context within which all operational and project plans are created.

## Role
The strategic plan is the organizing document of organizational direction. It answers: where are we going, why, and what major bets will get us there? Strategic plans operate at a level of abstraction where individual tasks are invisible — they specify initiatives, not tasks; directions, not schedules. Their function is to align the entire organization around a coherent set of choices and to make explicit the trade-offs that strategic choices require. Without a strategic plan, operational and project plans are locally coherent but strategically random.

## Properties
- **Long horizon** — 3-5 years; far enough to encompass major initiatives, close enough to be meaningful
- **Initiative level** — specifies major initiatives and capabilities to build, not specific projects or tasks
- **Resource allocation** — includes a view of how significant resources (budget, headcount, leadership attention) are distributed across strategic priorities
- **Explicit trade-offs** — a strategic plan that says yes to everything is not a strategy; a real strategic plan says yes to some things and no (or not yet) to others
- **Living document** — reviewed annually; updated when conditions change materially

## Behavior
```
Given: an organization with a mission, a current state, and a desired future state
Apply: strategic analysis — assess external environment, internal capabilities, options; make directional choices; allocate resources
Yield: a strategic plan with defined goals, major initiatives, resource allocation, and explicit trade-off decisions
```

## Interactions
- **planning-horizon-cascade** — the strategic plan is the top of the horizon cascade; all other plans derive from it
- **OKRs** — annual OKRs are the first-year slice of the strategic plan
- **operational-plan** — the operational plan translates strategic intent into annual execution
- **portfolio-planning** — portfolio priorities are derived from the strategic plan
- **scenario-planning** — strategic plans are often developed using scenario planning to handle long-horizon uncertainty

## Failure Modes
- **Strategy without allocation** — a strategic plan that states priorities but does not reallocate resources to match; priorities are wishes
- **Annual plan masquerading as strategy** — a one-year operational plan with a three-year header; not actually strategic
- **Strategy without trade-offs** — a strategy that includes every possible priority; not a strategy, a wish list
- **Static strategy** — a strategy created once and never updated despite significant environmental change
- **Strategy-execution gap** — a beautiful strategic plan that nobody consults during operational planning; the cascade is broken

## Composes Into
- **planning-horizon-cascade** — the strategic plan is the apex of the cascade
- **integrated-planning-cycle** — strategic planning is the annual reset of the integrated planning cycle
- **portfolio-planning** — portfolio prioritization operates within strategic plan boundaries
- **operational-plan** — the operational plan is the first-year execution of the strategic plan

## uncode.it Analog
**top-level configuration that constrains all sub-processes** — The strategic plan is the top-level configuration: the parameters that shape all downstream behavior. Just as application configuration sets the boundaries within which all processes operate (database connections, feature flags, resource limits), the strategic plan sets the boundaries within which all organizational processes operate (investment priorities, strategic bets, resource allocations). Sub-plans that contradict the strategic plan are like sub-processes that ignore their configuration.
