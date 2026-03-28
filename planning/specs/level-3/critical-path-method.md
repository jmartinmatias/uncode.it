---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: longest pipe in a dependency graph
---

# Critical Path Method — L3 Planning Primitive

## Primitive
Identify the longest dependency chain through a project network; this chain determines the earliest possible completion date and has zero float — any delay to any task on it delays the project.

## Role
CPM is the technique that converts a dependency graph into a schedule insight. It answers the question that every project planner needs answered: what is the minimum possible duration for this project, and which tasks determine that duration? The critical path is not the most important work (though it often is) — it is the work where any slip directly causes a project slip. CPM tells planners where to focus schedule management attention and where flexibility exists.

## Properties
- **Deterministic** — CPM uses single-point duration estimates; this is a limitation (see: monte-carlo-simulation for probabilistic variant)
- **Forward pass** — calculates early start and early finish for each task (working forward from the start)
- **Backward pass** — calculates late start and late finish for each task (working backward from the end)
- **Float calculation** — float = late start − early start; zero-float tasks are on the critical path
- **Dynamic** — the critical path can change during execution as actuals differ from estimates; monitoring must track whether the critical path shifts

## Behavior
```
Given: a network of tasks with duration estimates and dependencies
Apply: forward pass (earliest times) + backward pass (latest times) → float calculation for each task
Yield: critical path (zero-float tasks), earliest project completion date, and float for all non-critical tasks
```

## Interactions
- **dependency-graph** — CPM operates on the dependency graph; the graph is required input
- **estimate** — task duration estimates are CPM's primary input; estimate accuracy directly affects CPM's output
- **timeline** — CPM produces the critical spine around which the timeline is organized
- **buffer** — critical chain project management extends CPM by replacing task-level buffers with project-level buffers
- **parallel-planning** — CPM reveals which tasks can run in parallel (non-critical path tasks with float)

## Failure Modes
- **Single-point estimate reliance** — CPM's precision is false; duration estimates are uncertain, making the critical path itself uncertain
- **Static path fallacy** — assuming the critical path identified at planning time remains the critical path throughout execution; it changes
- **Ignoring near-critical paths** — focusing only on the identified critical path while ignoring paths with minimal float; these become the new critical path after small delays
- **CPM without float management** — identifying the critical path but not using float information to protect it through focused management attention
- **Incompatible graph** — applying CPM to an incomplete or incorrectly specified dependency graph produces wrong answers confidently

## Composes Into
- **project-plan** — CPM analysis is a core technique in project planning
- **resource-leveling** — after CPM identifies the schedule, resource leveling adjusts it for resource constraints
- **monte-carlo-simulation** — probabilistic CPM using monte carlo methods
- **timeline** — the CPM output becomes the basis for the project timeline

## uncode.it Analog
**longest pipe in a dependency graph** — The critical path is the longest `pipe` in the dependency graph: the sequential chain of transformations that determines how long the total pipeline takes from start to finish. Just as the throughput of a pipeline is determined by its slowest component, the duration of a project is determined by its longest sequential dependency chain. Parallelizing non-critical work doesn't help until the critical path itself is shortened.
