---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: identity
---

# State — L0 Planning Primitive

## Primitive
The current configuration of the system being planned; the starting point from which all actions depart and against which all progress is measured.

## Role
You cannot plan from an unknown position. State is the honest assessment of where things are now — not where they should be, not where they were last quarter, but where they actually are. Good planning begins with a rigorous state assessment because every subsequent decision depends on it. The planner who is unclear on current state will sequence actions incorrectly, misestimate the gap to goal, and build plans that do not connect to reality. State also changes as actions execute; tracking state change is what monitoring does.

## Properties
- **Observability** — state must be knowable; if current state cannot be assessed, planning cannot begin
- **Temporality** — state is always a snapshot at a specific moment; it changes as actions execute
- **Multi-dimensionality** — state has many dimensions: resource levels, progress on milestones, environmental conditions, stakeholder positions
- **Baseline function** — state at plan initiation serves as the baseline against which all progress is measured
- **Gap definition** — the gap between current state and goal state is what the plan must close; understanding this gap shapes the entire plan

## Behavior
```
Given: the system being planned
Apply: state assessment — observe and document the current configuration across all relevant dimensions
Yield: a state snapshot that serves as the planning baseline
```

## Interactions
- **goal** — the goal defines the target state; current state defines where the plan begins; the gap between them is what must be bridged
- **action** — actions transform state; each action takes current state as input and produces a new state as output
- **monitor** — the operation that tracks state change during execution
- **revise** — when actual state diverges from planned state, the plan must be revised
- **assumption** — assumptions often include assumptions about current state that may be wrong

## Failure Modes
- **State denial** — refusing to acknowledge bad current state because it is uncomfortable
- **Stale state** — planning from an outdated state assessment; especially dangerous in fast-moving environments
- **Partial state** — assessing some dimensions of current state but missing critical ones (financial position known, technical debt unknown)
- **Confusing desired state with current state** — planning from where you want to be rather than where you are
- **State measurement lag** — the time it takes to measure state introduces lag; acting on state information that is already outdated

## Composes Into
- **plan** — every plan encodes the starting state (baseline) and target state (goal)
- **milestone** — checkpoints verify that state has progressed as expected
- **monitor** — the operation that continuously assesses state change during execution
- **revise** — triggered when actual state diverges meaningfully from planned state

## uncode.it Analog
**identity** — State is `identity` applied to the system: the thing as it is before any transformation. Just as `identity(x) = x` returns the input unchanged, state assessment asks "what is actually here, without transformation or wishful thinking?" Every plan is a sequence of state transformations; knowing the initial state with precision is what makes the sequence computable.
