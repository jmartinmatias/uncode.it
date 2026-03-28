---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: defer (delay without abandoning)
---

# Defer — L1 Planning Primitive

## Primitive
Push an action or goal to a later horizon when current capacity is insufficient, without abandoning or cancelling it.

## Role
Defer is the operation that manages the gap between what could be done and what can be done now. It is distinct from cancel (which removes work permanently) and from forget (which removes work invisibly). Defer is explicit: the work is acknowledged, its current infeasibility is acknowledged, and it is formally moved to a future horizon where it will be reconsidered. The discipline of explicit deferral keeps the backlog honest — it captures real work that was real enough to plan but not schedulable now.

## Properties
- **Explicitness** — a deferred item must be explicitly recorded; silent deferrals are invisible drops
- **Horizon assignment** — deferred items should be assigned a re-evaluation horizon, not left in limbo
- **Non-abandonment** — defer is not cancel; the deferred item remains visible and will be reconsidered
- **Capacity signal** — frequent deferrals signal that planned scope exceeds capacity; this is data, not failure
- **Priority preservation** — the deferred item retains its priority ranking in the backlog for when capacity allows

## Behavior
```
Given: an action or goal that is valid but cannot be scheduled in the current horizon due to capacity constraints
Apply: explicit deferral — document the item, assign it to a future re-evaluation horizon, keep it in the backlog
Yield: current plan reduced to feasible scope; deferred items tracked for future consideration
```

## Interactions
- **backlog** — deferred items go into the backlog at their priority level
- **prioritize** — defer is the outcome when prioritization results in more items than capacity; lower-priority items are deferred
- **cancel** — defer vs. cancel is a deliberate distinction; defer preserves optionality, cancel closes the option
- **rolling-wave** — rolling-wave planning uses explicit deferral as its mechanism for managing future uncertainty
- **horizon** — defer moves an item to a future horizon; the current horizon remains feasible

## Failure Modes
- **Silent deferral** — dropping items from the plan without acknowledging them; they disappear and create trust issues when stakeholders ask for them
- **Indefinite deferral** — deferring without a re-evaluation horizon; the item lives in the backlog forever without attention
- **Defer as avoidance** — using deferral to avoid making cancellation decisions; the backlog grows infinite and meaningless
- **Over-deferral** — deferring so many items that the remaining plan is insufficient to achieve the goal
- **Deferral without communication** — deferring items that stakeholders are counting on without informing them

## Composes Into
- **backlog** — deferred items populate the backlog
- **rolling-wave** — explicit deferral is the mechanism rolling-wave uses to manage future-horizon uncertainty
- **adaptive-planning** — adaptive planning uses frequent deferral and re-prioritization as normal operating mode
- **cancel** — when deferred items are reviewed and found no longer valuable, they are cancelled

## uncode.it Analog
**defer** — Defer maps directly to the computational `defer` primitive: delay execution without abandoning it. Just as `defer` in Go schedules a function to run when the surrounding function exits rather than running it now, planning's Defer schedules work to be reconsidered at a future horizon rather than executing it now. The work is queued, not deleted.
