---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: decompose from interface to implementation
---

# Top-Down Planning — L4 Planning Primitive

## Primitive
Start with the strategic goal, decompose into components, then sub-components, until reaching executable tasks; ensures strategic alignment but risks losing contact with operational reality.

## Role
Top-down planning establishes alignment before detail. It begins with what must be achieved at the highest level, decomposes toward how, and terminates when execution-level tasks are defined. The advantage is strong strategic coherence: every task traces to a goal, every goal traces to a strategy. The risk is that planners at the top of the decomposition may not know what is actually feasible or what the work actually requires at the execution level — producing goals that are strategically aligned but operationally impossible.

## Properties
- **Hierarchy-respecting** — plans flow from strategic to operational to tactical; each level constrains the level below
- **Alignment guarantee** — every task traces to a strategic goal; alignment is structurally enforced
- **Feasibility risk** — high-level planners may not know the true cost, complexity, or constraints at the execution level
- **Speed of establishment** — top-down planning can be done quickly by a small group with strategic knowledge
- **Cascade requirement** — requires effective cascade from strategic to operational to tactical levels; breakdown at any cascade point loses alignment

## Behavior
```
Given: a strategic goal established by senior leadership
Apply: hierarchical decomposition — break goal into initiatives, break initiatives into projects, break projects into tasks
Yield: a fully decomposed plan where every element traces to the strategic goal
```

## Interactions
- **bottom-up-planning** — top-down and bottom-up are complementary; top-down sets alignment, bottom-up provides feasibility checks
- **decompose** — top-down planning is the pattern that applies Decompose hierarchically from strategy to execution
- **planning-horizon-cascade** — the cascade pattern is the formalized version of top-down planning across time horizons
- **OKRs** — OKR cascades are a common mechanism for top-down alignment

## Failure Modes
- **Ivory tower planning** — strategic goals set without operational feasibility knowledge; teams receive goals that cannot be achieved with available resources
- **Alignment without ownership** — goals are cascaded but teams do not genuinely own them; compliance without commitment
- **Lost translation** — strategic intent is lost as goals pass through layers; bottom-level tasks no longer connect to the original goal's spirit
- **Underestimation** — top-down estimating without bottom-up validation; consistently underestimates required effort
- **Rigid cascade** — cascading goals without allowing teams to shape them; kills the local knowledge that makes plans achievable

## Composes Into
- **planning-horizon-cascade** — the pattern that connects multiple strategic time horizons top-down
- **strategic-plan** — strategic planning is inherently top-down
- **integrated-planning-cycle** — the planning cycle begins with top-down goal setting and ends with bottom-up execution
- **OKRs** — the OKR cascade is a structured top-down planning mechanism

## uncode.it Analog
**decompose from interface to implementation** — Top-down planning decomposes from interface (strategic goal, what must be achieved) to implementation (tasks, how it will be achieved). Just as API-first design defines the interface before writing the implementation, top-down planning defines the strategic interface before designing the operational implementation. The risk in both cases is that the interface designers may not understand the implementation constraints.
