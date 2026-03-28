---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: resource (capacity that can be exhausted)
---

# Resource — L0 Planning Primitive

## Primitive
Anything finite required to execute actions: time, money, people, attention, energy — the inputs that plans consume and that cannot be simultaneously applied to two purposes.

## Role
Resources are the material constraint of planning. Every action requires resources; every resource is finite; no resource can be in two places at once. This triple fact means that planning is fundamentally an allocation problem: which resources go to which actions in which order. The planner who does not account for resource constraints produces fantasy, not plans. Resource estimation is the most frequently wrong step in planning because people systematically underestimate consumption.

## Properties
- **Finitude** — resources are bounded; a plan that assumes infinite resources is not a plan
- **Depletability** — resources are consumed by action; once used, that unit is gone (except for some regenerating resources)
- **Fungibility** — some resources are fungible (money can substitute for time up to a point); others are not (expertise cannot be bought instantly)
- **Simultaneity constraint** — the same resource unit cannot be applied to two tasks at once; the root cause of scheduling conflicts
- **Regeneration rate** — some resources regenerate (attention recovers with rest); others do not (spent budget is gone); planning must account for both

## Behavior
```
Given: a set of actions to be executed and a pool of available resources
Apply: resource allocation — assign resource units to actions based on estimated consumption
Yield: a resource-feasible plan where total consumption does not exceed supply
```

## Interactions
- **time** — time is a special resource; unlike others, it cannot be stored, borrowed against, or regenerated
- **action** — every action consumes resources; the estimate of how much is always uncertain
- **budget** — the formal structure that allocates finite resources across the plan
- **capacity-planning** — the system-level process of matching resource supply to demand over time
- **assign** — the operation that binds a specific resource to a specific action

## Failure Modes
- **Resource optimism** — assuming people will work at 100% capacity with no overhead, vacation, or context-switching
- **Hidden resource consumption** — failing to account for resources consumed by coordination, communication, and management overhead
- **Resource contention blindness** — planning actions that share the same scarce resource without accounting for the conflict
- **Resource hoarding** — allocating resources to low-priority work to preserve the ability to say no, rather than allocating to highest-value work
- **Fungibility assumption** — believing money can always substitute for time or skill; some resources cannot be replaced at any price in the required timeframe

## Composes Into
- **budget** — the formal allocation of financial resources across the plan
- **resource-plan** — the complete mapping of who does what when, with capacity constraints
- **capacity-planning** — the system-level process of matching resource supply to demand
- **resource-leveling** — the technique of smoothing resource demand to prevent overallocation

## uncode.it Analog
**resource** — A planning resource directly maps to the computational `resource` primitive: a capacity that can be exhausted. Just as a connection pool or semaphore limits concurrent execution, a planning resource limits concurrent action. When the resource is full, new actions must wait, be deferred, or cause other actions to be cancelled.
