---
reviewed: 2026-03-28
level: L5
type: plan-type
uncode_analog: runtime configuration that implements the strategic interface
---

# Operational Plan — L5 Planning Primitive

## Primitive
A one-year plan that translates strategic direction into specific operational goals, resource allocations, and organizational commitments; the document that tells people how the organization will actually function this year.

## Role
The operational plan is where strategy becomes action. Strategy says where to go; the operational plan says what we will do this year to move in that direction given available resources. Unlike project plans (temporary, with defined ends), operational plans cover ongoing organizational functions. Unlike strategic plans (directional, 3-5 years), operational plans are specific enough to drive budgeting, hiring, and quarterly review. The operational plan is the annual contract between leadership and the organization.

## Properties
- **Annual scope** — covers a single fiscal year or planning year; updated annually
- **Resource specificity** — includes specific budget and headcount allocations; vague operational plans are not plans
- **OKR alignment** — operational goals should align with and flow from the strategic plan via annual OKRs
- **Cross-functional coherence** — operational plans across functions must be coherent with each other; departmental plans that conflict produce organizational friction
- **Quarterly milestones** — operational plans should include quarterly checkpoints at which progress is reviewed and adjustments made

## Behavior
```
Given: a strategic plan and annual resource allocation
Apply: translation — convert strategic priorities into annual operational goals with specific resource allocations and quarterly milestones
Yield: an operational plan that tells each function what it will accomplish this year and with what resources
```

## Interactions
- **strategic-plan** — the operational plan derives from and is constrained by the strategic plan
- **planning-horizon-cascade** — the operational plan is the one-year level in the horizon cascade
- **budget** — the operational plan and budget are closely linked; the plan describes what is to be done, the budget describes the resource allocation to do it
- **OKRs** — annual OKRs are the goal-setting mechanism for the operational plan
- **integrated-planning-cycle** — the annual operational planning cycle produces the operational plan

## Failure Modes
- **Strategy-operation disconnect** — an operational plan that does not visibly connect to strategic priorities
- **Function-by-function planning** — each department creates its own operational plan without cross-functional coordination; produces organizational misalignment
- **Plan without accountability** — an operational plan with no clear ownership for each goal; goals without owners are not achieved
- **Annual creation, quarterly obsolescence** — operational plans created in November for the coming year that are never updated; stale by Q2
- **Budget-led planning** — the budget drives the operational plan rather than the plan driving the budget; financial constraints override strategic intent

## Composes Into
- **integrated-planning-cycle** — the operational planning cycle is the annual layer of the integrated cycle
- **capacity-planning** — the operational plan sets the demand that capacity planning must meet
- **portfolio-planning** — the operational plan provides the context for portfolio prioritization
- **planning-horizon-cascade** — the operational plan is the one-year level in the cascade

## uncode.it Analog
**runtime configuration that implements the strategic interface** — The operational plan is runtime configuration: it implements the strategic interface (direction, goals, priorities) in the specific context of this year's resources, constraints, and opportunities. Just as runtime configuration translates a system's interface commitments into actual behaviors given the current environment, the operational plan translates strategic commitments into actual organizational behaviors given this year's resources.
