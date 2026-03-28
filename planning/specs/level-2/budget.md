---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: ratio of resource to work
---

# Budget — L2 Planning Primitive

## Primitive
The formal allocation of finite resources — money, time, headcount — across the plan; the resource constraint made explicit and binding.

## Role
A budget is a plan for resources. It answers the question: who gets what capacity to do which work? Without a budget, resource allocation happens ad hoc — whoever asks most urgently, whoever has the most authority, whoever notices the shortage first. A budget converts resource scarcity from an ongoing negotiation into an upfront decision. It also makes the cost of the plan visible: the budget shows what the plan actually requires, enabling the legitimate question "is this goal worth this investment?"

## Properties
- **Allocation specificity** — a budget assigns specific resource amounts to specific purposes; a total without allocation is not a budget
- **Constraint function** — the budget is a binding constraint; exceeding it requires explicit authorization
- **Time-period binding** — budgets cover defined time periods; annualized budgets are most common, but project budgets can span multiple years
- **Variance tracking** — a budget without variance tracking is a starting number, not a management tool
- **Contingency inclusion** — a budget without contingency reserves is an optimistic budget; realistic budgets include explicit contingency

## Behavior
```
Given: a set of plan activities with resource estimates
Apply: allocation — assign resource amounts to activities respecting total capacity constraint
Yield: a budget that shows how total available resources are distributed across planned activities
```

## Interactions
- **resource** — the budget is the formal structure for resource allocation; it operationalizes the resource atom
- **estimate** — budget is built from resource estimates; estimate quality determines budget accuracy
- **constraint** — the total budget is a hard constraint; plans must fit within it or the goal must be revised
- **beyond-budgeting** — the evolution pattern that replaces fixed annual budgets with dynamic allocation
- **variance** — tracking actual spend against budget is the financial equivalent of monitoring plan execution

## Failure Modes
- **Sandbagged budgets** — teams inflate estimates to build hidden buffer; creates waste and erodes trust
- **Budget anchoring** — this year's budget becomes next year's starting point regardless of changed scope or priorities
- **Budget-goal inversion** — budgets drive decisions rather than goals; teams optimize for spending the budget rather than achieving the goal
- **Missing contingency** — zero-contingency budgets are guaranteed to require mid-cycle overruns or scope cuts
- **Budget opacity** — resource holders do not know how much of their budget remains; allocation decisions made blindly

## Composes Into
- **resource-plan** — the budget is the financial dimension of the resource plan
- **project-plan** — every project plan includes a budget
- **capacity-planning** — the system that matches budget allocation to capacity demand
- **portfolio-planning** — portfolio budgets are allocated across projects according to strategic priority

## uncode.it Analog
**ratio of resource to work** — A budget is a `ratio`: the fraction of total available resources allocated to each component of the plan. Just as a rate limits how much of a resource can be consumed per unit of time, a budget limits how much of a resource can be consumed per unit of scope. Budget monitoring is checking whether the actual ratio of consumption to completion matches the planned ratio.
