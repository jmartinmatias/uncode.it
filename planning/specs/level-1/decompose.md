---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: split
---

# Decompose — L1 Planning Primitive

## Primitive
Break a complex goal into smaller, actionable sub-goals or tasks until each element is executable by a single person or team within a defined timeframe.

## Role
Decompose is what makes large goals tractable. A goal like "launch a product" cannot be executed — it must be broken down until each component is concrete enough to estimate, assign, and schedule. Decomposition also reveals what the goal actually requires: the process of breaking it down surfaces hidden work, dependencies, and resource needs that were invisible at the goal level. The quality of decomposition determines whether the plan reflects reality or aspiration.

## Properties
- **Completeness** — the decomposed parts must cover the whole; nothing is missed
- **Mutual exclusivity** — ideally, sub-goals do not overlap; double-counting creates phantom parallelism
- **Actionability** — decomposition continues until each leaf node is assignable, estimable, and executable
- **Traceability** — each decomposed element must trace back to a parent goal; orphaned tasks are a failure signal
- **Hierarchy** — decomposition is recursive; goals decompose into sub-goals which decompose into tasks

## Behavior
```
Given: a complex goal that cannot be directly executed
Apply: recursive decomposition — identify the major components, then decompose each component further
Yield: a hierarchy of goals and tasks where every leaf node is assignable and executable
```

## Interactions
- **work-breakdown-structure** — the formal technique for systematic decomposition
- **goal** — decomposition operates on goals; it is the primary technique for making goals operational
- **action** — decomposition terminates when each element is a concrete, executable action
- **dependency** — decomposition reveals dependencies between sub-goals that were invisible at the goal level
- **estimate** — decomposition creates the units that can be estimated; large goals cannot be estimated

## Failure Modes
- **Premature termination** — stopping decomposition before reaching actionable units; leaves pseudo-tasks that cannot be executed
- **Over-decomposition** — breaking work into tasks so small that coordination overhead exceeds the work itself
- **Solution embedding** — decomposing into "how" rather than "what"; prematurely specifying the implementation
- **Missing work** — decomposing the visible work but missing hidden work (testing, documentation, coordination)
- **False independence** — decomposing into sub-goals that appear independent but have hidden dependencies

## Composes Into
- **work-breakdown-structure** — the formal structure produced by systematic decomposition
- **task** — the leaf node of decomposition; an assignable unit of work
- **dependency-graph** — decomposition reveals the dependencies between sub-goals
- **estimate** — decomposed tasks are the units that enable estimation

## uncode.it Analog
**split** — Decompose is `split`: divide a complex whole into independent or sequenced parts. Just as `split(list)` divides an array into manageable parts for parallel processing, Decompose divides a goal into manageable components for parallel or sequential execution. The quality of the split determines whether the parts can actually be worked independently.
