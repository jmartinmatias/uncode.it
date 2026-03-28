---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: bottleneck-first optimization
---

# Theory of Constraints — L7 Planning Primitive

## Primitive
Goldratt's framework: every system has exactly one binding constraint at any moment; improving anything other than the constraint does not improve system throughput; identify, exploit, and elevate the constraint before all else.

## Role
The Theory of Constraints is the most operationally powerful planning framework because it tells planners where not to focus. In any system, most improvement efforts are wasted because they improve non-bottleneck resources. TOC provides the discipline to identify the one constraint that actually limits throughput and to focus all improvement effort there. The five focusing steps — identify, exploit, subordinate, elevate, repeat — provide a repeatable planning process that guarantees throughput improvement.

## Properties
- **Single constraint** — the system has exactly one binding constraint; if it appears to have two, one is actually causing the other or they are so close that one is dominant
- **Throughput orientation** — the goal is to increase throughput (the rate at which the system generates its goal); cost reduction is secondary
- **Exploit before elevate** — before investing in more capacity (elevate), first maximize the use of existing constraint capacity (exploit)
- **Subordination** — all non-constraint resources should be managed to protect and feed the constraint; not to maximize their own utilization
- **Constraint migration** — when one constraint is resolved, the bottleneck moves; the process repeats

## Behavior
```
Given: a system with a defined throughput goal
Apply: five focusing steps — (1) identify the constraint, (2) exploit it, (3) subordinate everything else, (4) elevate it, (5) repeat
Yield: progressive improvement in system throughput by focusing all improvement effort on the binding constraint
```

## Interactions
- **constraint-first** — the planning pattern derived from TOC
- **constraint** — TOC is the theoretical framework for the constraint atom; it explains why constraints matter and how to manage them
- **priority** — TOC's subordination principle says all priorities must be set relative to the constraint's needs
- **critical-path-method** — the critical path is the project-level constraint; CPM is TOC applied to project scheduling
- **resource-leveling** — resource leveling protects the constraint resource from overloading

## Failure Modes
- **Multi-constraint confusion** — attempting to manage multiple constraints simultaneously; spreads improvement effort across non-bottlenecks
- **Local optimization** — measuring and improving non-constraint resources to their maximum; hurts the constraint
- **Elevation without exploitation** — investing in expanding constraint capacity before fully exploiting existing capacity
- **Constraint identification error** — improving the wrong thing because the constraint was misidentified
- **Static constraint assumption** — treating the current constraint as permanent; missing the migration when it is resolved

## Composes Into
- **constraint-first** — the planning pattern derived from TOC
- **capacity-planning** — TOC informs where capacity investments produce the highest system-level return
- **resource-leveling** — TOC principles guide resource leveling for constraint resources
- **strategic-plan** — strategic plans should identify the strategic constraint as the primary focus

## uncode.it Analog
**bottleneck-first optimization** — TOC is bottleneck-first optimization: profile the system, find the bottleneck, optimize it, repeat. Just as Amdahl's Law says that the speedup from optimizing a component is limited by the fraction of time spent in that component, TOC says that the throughput gain from improving a non-constraint is zero until the constraint is improved. Always profile before optimizing; always identify the constraint before planning improvements.
