---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: dependency graph (same concept)
---

# Dependency Graph — L2 Planning Primitive

## Primitive
The map of which tasks must precede which others; reveals the critical path, the parallelism available, and the bottlenecks that constrain schedule.

## Role
The dependency graph is the skeleton of the plan. It expresses the logical order of all work, independent of calendar time or resource assignment. Before scheduling can occur, the dependency graph must be understood. The critical path — the longest chain through the graph — determines the minimum possible project duration. Work not on the critical path has float — it can be delayed without affecting the end date. Work on the critical path has no float — any delay there delays the project.

## Properties
- **Directed** — the graph is directed; edges represent "must precede" relationships, which are asymmetric
- **Acyclicity requirement** — a valid dependency graph is a DAG (directed acyclic graph); cycles create deadlocks where nothing can start
- **Critical path** — the longest path through the graph from start to end; determines minimum project duration
- **Float** — non-critical tasks have float (slack): the amount of time they can be delayed without delaying the project end
- **Parallelism revelation** — tasks with no dependencies between them can run in parallel; the graph reveals this explicitly

## Behavior
```
Given: a set of tasks with their predecessor relationships
Apply: graph construction — represent tasks as nodes, dependencies as directed edges
Yield: a DAG that encodes the valid execution ordering and reveals critical path and parallel workstreams
```

## Interactions
- **dependency** — dependency is the atom; the dependency graph is the structure that collects all dependencies
- **critical-path-method** — the technique that operates on the dependency graph to find the critical path
- **sequence** — the sequence operation resolves the dependency graph into a valid execution order
- **parallel-planning** — the pattern that exploits the absence of edges between tasks to run them simultaneously
- **milestone** — milestones are often represented as nodes in the dependency graph

## Failure Modes
- **Incomplete graph** — missing dependencies; the graph appears to show more parallelism than actually exists
- **False dependencies** — edges representing preferences rather than logical requirements; hides real parallelism
- **Dependency cycles** — A depends on B depends on A; the graph becomes invalid; requires redesigning the work
- **Overly granular graph** — too many fine-grained tasks with too many dependencies; unmaintainable
- **Static graph fallacy** — treating the dependency graph as fixed when it changes as the project evolves

## Composes Into
- **critical-path-method** — the technique that finds the critical path in the dependency graph
- **timeline** — the dependency graph is the input to scheduling; the timeline is the output
- **project-plan** — dependency analysis is a core component of project planning
- **parallel-planning** — the dependency graph reveals which workstreams can be run in parallel

## uncode.it Analog
**dependency graph** — The planning dependency graph is the computational dependency graph: the same concept applied to tasks rather than functions or modules. Just as a software build system uses a dependency graph to determine which modules must be compiled before which others, a planning dependency graph determines which tasks must complete before which others can begin. The algorithms are the same; the domain differs.
