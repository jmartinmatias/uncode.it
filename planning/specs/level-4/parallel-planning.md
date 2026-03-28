---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: concurrent execution of independent workstreams
---

# Parallel Planning — L4 Planning Primitive

## Primitive
Run multiple independent workstreams simultaneously where dependencies allow; compress the timeline at the cost of increased coordination overhead.

## Role
Parallel planning exploits the absence of dependencies. Where serial planning is simple but slow, parallel planning is faster but requires coordination across concurrent workstreams. The decision to parallelize is a trade-off: compression of elapsed time against overhead of managing concurrency, risk of integration failures when parallel streams must merge, and increased complexity of monitoring multiple simultaneous workstreams. Parallel planning is most valuable when time is the primary constraint and coordination capacity is available.

## Properties
- **Dependency-gated** — parallel execution is only possible between tasks with no dependency between them; parallel planning begins with dependency analysis
- **Coordination overhead** — each parallel workstream adds coordination overhead; the benefit of parallelism must exceed this overhead
- **Integration risk** — parallel workstreams must eventually integrate; integration failures can eliminate the time savings from parallelism
- **Resource multiplication** — parallel workstreams require multiple teams working simultaneously; parallelism requires resource availability
- **Communication intensity** — parallel workstreams need tight communication to surface emerging dependencies and integration issues early

## Behavior
```
Given: a project with independent workstreams and time as the primary constraint
Apply: dependency analysis to identify which workstreams can run simultaneously; assign resources to each; establish integration points
Yield: a compressed timeline with multiple concurrent workstreams and defined integration checkpoints
```

## Interactions
- **dependency** — parallel planning is only possible where dependencies are absent; dependency analysis is the prerequisite
- **dependency-graph** — the dependency graph reveals which tasks can run in parallel
- **sequence** — parallel planning deliberately avoids serializing tasks that could run simultaneously
- **critical-path-method** — CPM reveals which tasks are on the critical path (serial) and which have float (potential parallel)
- **resource** — parallel workstreams require resources assigned to each; parallel planning requires resource availability

## Failure Modes
- **False independence** — parallelizing workstreams that have hidden dependencies; integration failure is the result
- **Coordination collapse** — the coordination overhead of parallel workstreams exceeds the time savings from parallelism
- **Integration failure** — parallel streams produce incompatible results at the integration point; re-work eliminates the parallelism benefit
- **Resource overcommitment** — planning parallel workstreams without the resources to staff them simultaneously
- **Dependency discovery late** — hidden dependencies discovered when parallel streams must merge; expensive to remediate

## Composes Into
- **project-plan** — parallel planning determines the project plan's workstream structure
- **critical-path-method** — CPM identifies the critical serial path; everything else is a candidate for parallelization
- **timeline** — a parallel plan produces a timeline with multiple simultaneous workstream lanes
- **resource-plan** — parallel planning requires more resources than serial; the resource plan must account for simultaneous demand

## uncode.it Analog
**concurrent execution of independent workstreams** — Parallel planning is concurrent execution: independent tasks run on separate threads/goroutines/actors simultaneously. Just as concurrent programming requires careful dependency analysis to determine which operations can be parallelized (and must handle synchronization at shared state points), parallel planning requires dependency analysis to determine which workstreams can be parallelized (and must handle integration at merge points).
