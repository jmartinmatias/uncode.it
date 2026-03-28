---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: map over current plan with correction
---

# Revise — L1 Planning Primitive

## Primitive
Update the plan in response to new information, changed conditions, or deviation from expected execution to restore feasibility and alignment with goals.

## Role
Revise is the planning operation that keeps plans alive. A plan that is never revised is a historical document, not a working tool. Revision is not failure — it is evidence of learning. The planner who refuses to revise because "we committed to this plan" is optimizing for consistency at the expense of reality. The philosophy "plan-as-hypothesis" recognizes that every plan is a bet on assumptions; when those assumptions are violated, revision is the intellectually honest response.

## Properties
- **Trigger-based** — revision should be triggered by specific conditions: significant variance from plan, material new information, or assumption violation — not by preference or politics
- **Scope calibration** — minor deviations require minor revisions; major deviations require comprehensive re-planning
- **Baseline preservation** — the original plan should be preserved as a record; revision creates a new version, not a replacement of history
- **Communication requirement** — revision must be communicated to all parties affected by the change
- **Limit structure** — continuous revision with no stable period prevents execution; there must be a pace of revision appropriate to the domain

## Behavior
```
Given: a committed plan and new information (execution variance, changed conditions, violated assumptions)
Apply: assessment of delta magnitude, identify plan components that require change, update accordingly
Yield: a revised plan that incorporates new information while preserving unchanged components
```

## Interactions
- **monitor** — monitoring detects the deviations that trigger revision; monitor feeds revise
- **commit** — revision reopens the commitment; the revised plan must be re-committed
- **assumption-log** — violated assumptions are the primary trigger for plan revision
- **rolling-wave** — rolling-wave treats revision as scheduled and expected, not exceptional
- **adaptive-planning** — the pattern that makes revision the norm rather than the exception

## Failure Modes
- **Revision avoidance** — refusing to revise a plan that is clearly not working because of attachment to the original commitment
- **Continuous revision** — revising so frequently that there is never a stable plan to execute against
- **Partial revision** — updating some plan components but not propagating the implications throughout the plan
- **Unilateral revision** — one party revises the plan without informing or getting buy-in from others
- **Revision as scope expansion** — using revision as an opportunity to add scope rather than respond to reality

## Composes Into
- **plan** — every plan has a version history shaped by revisions
- **adaptive-planning** — the pattern built around frequent, disciplined revision
- **rolling-wave** — scheduled revision is the operating mode of rolling-wave planning
- **continuous-planning** — the evolution pattern that makes revision continuous rather than periodic

## uncode.it Analog
**map over current plan with correction** — Revise is `map(currentPlan, correctionFunction)`: apply a correction function to the current plan to produce an updated plan. Just as `map(list, f)` applies `f` to each element to produce a new list (preserving the structure while updating values), Revise applies the correction — new information, changed conditions — to each affected plan element to produce an updated but structurally similar plan.
