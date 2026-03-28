---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: backpressure and load balancing across time
---

# Resource Leveling — L3 Planning Primitive

## Primitive
Adjust the schedule to smooth resource demand over time, preventing overallocation peaks and underutilization troughs; trade schedule optimality for resource feasibility.

## Role
The schedule produced by CPM often demands impossible resource consumption at peak periods and wastes capacity at other times. Resource leveling adjusts the schedule to match resource supply — deferring tasks within their available float to smooth the demand curve. The result is a longer or equal schedule (resource leveling never shortens the critical path) that is actually executable rather than theoretically optimal but practically impossible. Resource leveling is how plans become feasible, not just logical.

## Properties
- **Float utilization** — resource leveling shifts non-critical tasks within their float; critical tasks cannot be moved without extending the project
- **Trade-off** — resource leveling trades schedule compression for resource feasibility; some schedule extension is usually necessary
- **Resource histogram** — the primary diagnostic tool is the resource histogram (demand over time); leveling flattens the histogram within supply limits
- **Optimization complexity** — perfect resource leveling is NP-hard; practical implementations use heuristics
- **Constraint input** — resource leveling requires supply constraints as input; without knowing how many resources are available, there is nothing to level to

## Behavior
```
Given: a CPM-derived schedule with resource assignments and resource supply constraints
Apply: shift non-critical tasks within their float to reduce peak resource demand; accept schedule extension if required
Yield: a resource-feasible schedule where demand does not exceed supply in any time period
```

## Interactions
- **critical-path-method** — resource leveling operates on the CPM output; it adjusts the schedule while respecting the critical path
- **resource** — resource supply constraints are the primary input to leveling
- **buffer** — leveling may consume float that was previously available as buffer; the two interact
- **schedule** — resource leveling produces the final schedule; CPM produces the logical schedule, leveling makes it feasible
- **capacity-planning** — resource leveling at the project level; capacity planning at the organizational level

## Failure Modes
- **Leveling the critical path** — attempting to level critical tasks by extending their duration; this is impossible without extending the project
- **Supply-free leveling** — leveling without realistic supply constraints; produces a flat histogram that still exceeds actual capacity
- **Float consumption blindness** — leveling consumes float that was the schedule buffer; creates hidden schedule risk
- **Manual leveling at scale** — attempting to manually level a complex schedule; requires software for anything beyond trivial projects
- **One-time leveling** — leveling at plan creation and not re-leveling as actuals change the resource demand profile

## Composes Into
- **project-plan** — resource-leveled schedule is the scheduling component of the project plan
- **resource-plan** — resource leveling is the technique that produces a feasible resource plan
- **capacity-planning** — resource leveling principles apply at the capacity planning scale
- **timeline** — the leveled schedule produces the executable timeline

## uncode.it Analog
**backpressure and load balancing across time** — Resource leveling is backpressure applied to the schedule: when resource demand exceeds supply at any point in time, work is deferred (applying backpressure) to a later period with available capacity. This is exactly how a load balancer distributes requests across time: when the system is at capacity, new requests are queued rather than lost, and the queue drains as capacity becomes available.
