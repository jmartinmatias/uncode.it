---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: guard
---

# Constraint — L0 Planning Primitive

## Primitive
A condition that limits which plans are valid; a non-negotiable boundary that cannot be violated without abandoning the plan's legitimacy.

## Role
Constraints are not obstacles to planning — they are the structure that makes planning tractable. An unconstrained optimization problem over all possible futures is unsolvable. Constraints collapse the solution space to something a planner can navigate. The skilled planner does not resent constraints; they use them as the first filter, eliminating invalid paths before generating alternatives. The most useful planning exercise is often identifying which constraints are real and which are assumed.

## Properties
- **Non-negotiability** — a true constraint cannot be traded off; if it can be negotiated away for sufficient value, it is a preference, not a constraint
- **Boundary-defining** — constraints define the edge of the feasible region; they do not specify what to do, only what is ruled out
- **External vs. internal origin** — some constraints are external (legal, physical, regulatory); others are self-imposed (values, commitments); both must be honored but only the latter can be relaxed
- **Hierarchical** — some constraints are hard (legal requirements); others are soft (organizational preferences treated as hard); distinguishing them matters
- **Discoverable** — constraints are often implicit and must be surfaced before planning begins; invisible constraints produce plans that get vetoed

## Behavior
```
Given: a proposed plan or action
Apply: constraint check — does this violate any non-negotiable boundary?
Yield: valid (constraint satisfied) or invalid (constraint violated, plan must change)
```

## Interactions
- **goal** — constraints define what cannot be done in pursuit of the goal; they shape the path, not the destination
- **resource** — resource constraints (budget cap, headcount limit) are the most common class; they bound what is affordable
- **risk** — risks that become actualized can create new constraints on subsequent planning
- **assumption** — what appears to be a constraint may be an assumption; testing which is which unlocks new plans

## Failure Modes
- **Constraint inflation** — treating preferences as hard constraints; artificially narrowing the solution space
- **Invisible constraints** — failing to identify a binding constraint before planning begins; discovering it only when the plan fails
- **Constraint conflicts** — two constraints that together rule out all solutions; must be resolved before planning can proceed
- **Constraint relaxation without authorization** — treating a real constraint as optional because compliance is inconvenient
- **Constraint anchoring** — accepting the first set of constraints without questioning which are real vs. assumed

## Composes Into
- **constraint-first pattern** — the technique of identifying binding constraints before generating any plan
- **dependency-graph** — dependencies are a temporal form of constraint (B cannot start until A finishes)
- **plan** — a valid plan is one that satisfies all constraints while pursuing the goal

## uncode.it Analog
**guard** — A constraint is a `guard`: a boolean condition that must be true for execution to proceed. Just as a `guard` in a function returns early or rejects input that violates a precondition, a constraint filters out plans that violate non-negotiable conditions. A plan that violates a constraint is not a bad plan — it is not a plan at all.
