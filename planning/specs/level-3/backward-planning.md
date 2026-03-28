---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: reverse topological sort from target
---

# Backward Planning — L3 Planning Primitive

## Primitive
Start from the end goal and work backward to the present moment; reveal the critical dependencies that must be established now to make the goal achievable by the target date.

## Role
Backward planning solves the planning myopia problem: humans naturally plan forward from today, which means they underweight dependencies that must start immediately to be ready when needed. Backward planning starts at the deadline and works backward: "to achieve X by date D, Y must be complete by D−2 weeks; to have Y complete by then, Z must start by D−6 weeks; Z has a 4-week lead time, which means it must be initiated today." This often reveals that action must begin immediately on things that forward planning would have scheduled much later.

## Properties
- **Deadline-anchored** — backward planning requires a firm end date; without it, there is nothing to plan backward from
- **Dependency revelation** — working backward surfaces long-lead dependencies that forward planning tends to defer until too late
- **Lead time accounting** — backward planning naturally incorporates lead times; you work back from the deadline, not from the start of execution
- **Constraint discovery** — the backward path often reveals that the goal is not achievable by the stated deadline; this is valuable information
- **Urgency recalibration** — backward planning often surfaces that actions assumed to be future work must actually begin immediately

## Behavior
```
Given: a defined goal with a target completion date
Apply: backward derivation — starting from the goal, ask "what must be complete immediately before this for it to be achievable?" Repeat until today
Yield: a dependency chain anchored at the goal and extending back to the present, with immediate action requirements revealed
```

## Interactions
- **critical-path-method** — backward planning is a conceptual complement to CPM's backward pass; CPM formalizes it with math
- **dependency** — backward planning traces dependency chains in reverse; each step reveals a predecessor dependency
- **sequence** — the output of backward planning is a sequence anchored at the goal and working back to now
- **milestone** — backward planning produces the milestone sequence in reverse chronological order
- **schedule** — backward planning produces a schedule that can be executed forward

## Failure Modes
- **Unrealistic deadline acceptance** — backward planning from a deadline that is not achievable; the exercise produces a plan that requires more than available time
- **Missing dependencies** — the backward chain assumes that all dependencies are identified; missing one produces a plan that fails when the dependency is discovered
- **Ignoring uncertainty** — backward planning produces a deterministic chain; uncertainty in individual steps must be accounted for explicitly
- **Single path myopia** — identifying one backward path without checking for other required paths; parallel chains may also need to start now
- **Planning without doing** — backward planning that reveals immediate actions but does not result in those actions being initiated

## Composes Into
- **project-plan** — backward planning is a complement to standard project planning; particularly valuable for deadline-critical projects
- **critical-path-method** — CPM's backward pass formalizes backward planning mathematically
- **planning-horizon-cascade** — backward planning is used at each cascade level to determine what higher-level decisions must be made now
- **milestone** — milestones are the natural output of backward planning

## uncode.it Analog
**reverse topological sort from target** — Backward planning is a reverse topological sort: starting from the target node (goal), traverse the dependency graph backward to the source (today). Just as topological sort produces a valid forward execution order, reverse topological sort from the target reveals which nodes (actions) must be activated first to ensure the target is reachable in time. The algorithm is the same; the traversal direction is reversed.
