---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: timeout scope
---

# Horizon — L0 Planning Primitive

## Primitive
The time boundary of a plan; determines how far into the future the plan extends and what level of detail is meaningful at each distance from now.

## Role
The horizon defines the scope of the planning effort. Everything within the horizon deserves planning attention; everything beyond it is context at best, noise at worst. The horizon also determines granularity: near-term work within the next horizon deserves daily or weekly task-level planning; work at the far edge of the horizon deserves only goal-level treatment. Plans without explicit horizons suffer from scope creep — planners endlessly extend forward and never commit to execution.

## Properties
- **Granularity scaling** — detail should decrease as distance from now increases; planning three months out in daily tasks is waste; planning next week at the month level is insufficient
- **Appropriateness to domain** — a software sprint has a 2-week horizon; a corporate strategy has a 3-5 year horizon; the right horizon is domain-dependent
- **Update frequency** — shorter horizons update more frequently; a quarterly plan is revised quarterly; a 5-year strategy is revised annually at most
- **Cascade structure** — long-horizon plans set the context; short-horizon plans set the operations; the hierarchy is how strategy becomes execution
- **Commitment gradient** — commitment increases as horizon shrinks; work 2 weeks out should be fully committed; work 2 years out is directional

## Behavior
```
Given: a planning domain and a set of goals
Apply: horizon selection — determine the planning window that is long enough to matter and short enough to be meaningful
Yield: a defined planning scope with explicit granularity and update frequency
```

## Interactions
- **time** — horizon is a bounded window of time; time is the raw dimension; horizon is the chosen scope
- **goal** — the horizon must be long enough to encompass the goal; a horizon shorter than the goal's minimum completion time makes the goal infeasible
- **rolling-wave** — the technique that manages uncertainty by planning near-term work in detail and far-term work in outline
- **planning-horizon-cascade** — the pattern that connects strategic, operational, and tactical horizons
- **defer** — work beyond the current horizon is deferred to future horizons

## Failure Modes
- **Horizon myopia** — planning only what is immediately in front; misses long-lead dependencies that must be started now
- **Horizon grandiosity** — planning 5-year work in quarterly task detail; creates false precision and enormous waste
- **Horizon rigidity** — refusing to update the horizon when conditions change materially
- **Missing cascades** — having a long-horizon plan and a short-horizon plan with no connection between them
- **Infinite horizon planning** — never declaring a planning boundary; plans extend forever and never become concrete

## Composes Into
- **planning-horizon-cascade** — the pattern that connects multiple horizons into a coherent planning hierarchy
- **rolling-wave** — the technique that manages horizon uncertainty by advancing detail only as the horizon approaches
- **timeline** — the structure that places actions within the horizon
- **horizon** is both an atom and the fundamental scoping unit of every plan type

## uncode.it Analog
**timeout scope** — Horizon is the `timeout` scope: what falls within the allowed window versus what falls outside it. Just as `timeout(duration, fn)` defines the boundary within which a computation must complete, a planning horizon defines the boundary within which goals must be achieved. Work outside the horizon is not cancelled — it is simply not currently planned, just as work after a timeout is not destroyed but is no longer within scope.
