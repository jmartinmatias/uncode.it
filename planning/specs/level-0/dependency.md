---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: pipe
---

# Dependency — L0 Planning Primitive

## Primitive
A relationship where one action requires another to complete first before it can begin; the ordering constraint that determines which tasks must be serial and which can be parallel.

## Role
Dependencies are the skeleton of a plan. They determine which actions can run in parallel (enabling faster completion) and which must run in series (preventing parallelism). Understanding the dependency structure is prerequisite to scheduling: you cannot place actions in time correctly without knowing which require which. Dependencies also identify the critical path — the longest sequential chain that determines the earliest possible completion date. Most schedule overruns trace back to unidentified or underestimated dependencies.

## Properties
- **Directionality** — dependencies are asymmetric; A depends on B means B must finish before A starts, not the reverse
- **Transitivity** — if A depends on B and B depends on C, then A transitively depends on C; implicit dependencies can be invisible
- **Hard vs. soft** — hard dependencies are logical requirements (cannot build the roof before the walls); soft dependencies are preferences or risk management (prefer to finish testing before deploying)
- **External vs. internal** — internal dependencies are within the planner's control; external dependencies (waiting for a vendor, regulatory approval) are not
- **Bottleneck potential** — a single dependency that many tasks depend on creates a bottleneck; any delay in it cascades

## Behavior
```
Given: a set of actions to be executed
Apply: dependency analysis — for each action, identify which other actions must complete before it can begin
Yield: a dependency graph that reveals the valid ordering and critical path
```

## Interactions
- **sequence** — dependencies determine the valid sequences; sequence is the application of dependency structure to time
- **dependency-graph** — the data structure that maps all dependencies across the plan
- **critical-path-method** — the technique that finds the longest dependency chain
- **action** — dependencies relate actions to each other; every dependency connects exactly two actions
- **parallel-planning** — the pattern of exploiting the absence of dependencies to run workstreams simultaneously

## Failure Modes
- **Missing dependencies** — failing to identify a dependency until the dependent task is ready to start and cannot proceed
- **False dependencies** — treating tasks as sequential when they could be parallel; wastes time
- **Dependency cycles** — A depends on B and B depends on A; deadlock; requires redesigning the work
- **External dependency blindness** — treating external dependencies (vendor delivery, approval) as if they were within the plan's control
- **Dependency fragility** — a plan with many tight dependencies is brittle; a single delay cascades

## Composes Into
- **dependency-graph** — the complete map of all dependencies in the plan
- **critical-path-method** — the technique that identifies the critical path through the dependency graph
- **sequence** — the operation that orders actions respecting all dependencies
- **parallel-planning** — the pattern that exploits the absence of dependencies

## uncode.it Analog
**pipe** — A dependency is a `pipe`: B cannot start until A yields output. Just as `a |> b |> c` means each function in the chain receives the output of the previous, a planning dependency means each action can only begin when its predecessor is complete. Mapping out all dependencies is mapping out all the pipes in the plan — and revealing which pipes are bottlenecks.
