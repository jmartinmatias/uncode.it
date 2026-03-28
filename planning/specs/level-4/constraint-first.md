---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: find the bottleneck before optimizing anything else
---

# Constraint-First — L4 Planning Primitive

## Primitive
Identify the binding constraint before planning anything else; the Theory of Constraints applied to planning — every system has one bottleneck, and improvements elsewhere are irrelevant until that bottleneck is addressed.

## Role
Constraint-first planning prevents the most common planning waste: improving non-bottleneck processes while the actual constraint remains unchanged. Every project, program, and organization has a binding constraint — the one thing that limits throughput more than anything else. Planning that ignores this constraint produces detailed, optimized plans that all feed into an unresolved bottleneck. Constraint-first planning identifies the binding constraint as the first planning act and structures all subsequent planning around exploiting and elevating it.

## Properties
- **Single binding constraint** — in any system at any time, there is one binding constraint; Goldratt's insight is that everything else is subordinate to it
- **Constraint identification first** — the planning process begins with constraint identification, not goal decomposition
- **Exploit before elevate** — first maximize the throughput of the existing constraint before adding capacity (exploit before elevate)
- **Subordination discipline** — all non-constraint resources subordinate their planning to the needs of the constraint
- **Dynamic constraint** — once a constraint is addressed, the bottleneck moves elsewhere; constraint-first planning is an ongoing discipline

## Behavior
```
Given: a system or project with a throughput goal
Apply: constraint identification — find the single resource or step that limits throughput; focus planning attention there
Yield: a plan that is organized around maximizing throughput through the binding constraint
```

## Interactions
- **constraint** — the constraint atom is what this pattern identifies and exploits
- **resource** — the binding constraint is usually a resource; constraint-first planning protects that resource above all others
- **priority** — once the constraint is identified, everything is prioritized by its impact on the constraint
- **theory-of-constraints** — constraint-first is the planning application of the Theory of Constraints framework
- **critical-path-method** — the critical path is the planning analog of the constraint; both identify what limits throughput

## Failure Modes
- **Multiple constraint illusion** — identifying too many constraints; there is always one binding constraint, even if others are close
- **Non-binding optimization** — improving processes that feed the constraint rather than the constraint itself
- **Constraint identification error** — identifying the wrong constraint and optimizing against the wrong bottleneck
- **Elevation before exploitation** — spending to expand constraint capacity before first maximizing the use of existing capacity
- **Ignoring constraint migration** — resolving one constraint and failing to identify that the bottleneck has moved

## Composes Into
- **theory-of-constraints** — the framework from which constraint-first is derived
- **project-plan** — constraint-first shapes the structure of the project plan around the binding constraint
- **capacity-planning** — constraint-first determines where capacity investments produce the highest return
- **resource-leveling** — resource leveling for the constraint resource takes priority over all others

## uncode.it Analog
**find the bottleneck before optimizing anything else** — Constraint-first is the planning equivalent of profiling before optimizing: identify the bottleneck first, then optimize only where it matters. Just as optimizing a function that represents 1% of runtime produces 1% improvement while optimizing the 80% function produces 80x leverage, planning constraint-first focuses improvement effort where it produces the maximum throughput gain.
