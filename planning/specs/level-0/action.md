---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: apply
---

# Action — L0 Planning Primitive

## Primitive
A discrete step that transforms current state toward goal state; the unit of execution in a plan.

## Role
Actions are what plans are made of at the execution level. A plan without actions is an aspiration. Actions have inputs (resources, conditions), a process (what is done), and outputs (the transformed state). The planner's task is to identify the complete set of actions required, estimate their duration and resource consumption, establish their dependencies, and sequence them so that state moves from current to goal. The quality of action decomposition determines whether a plan is executable.

## Properties
- **Discreteness** — an action has a clear start and end; it produces a specific output or state change
- **Assignability** — an action can be assigned to a specific person or resource; vague actions cannot be assigned
- **Estimability** — an action's duration and resource consumption can be estimated; if they cannot, the action needs further decomposition
- **Dependency structure** — actions have predecessors (what must complete before this starts) and successors (what this enables)
- **Atomicity** — at the lowest level, an action is indivisible; it either completes or it does not; partial completion does not advance the plan

## Behavior
```
Given: current state and a defined step toward goal
Apply: execution — the person or system assigned performs the action
Yield: a new state that is closer to the goal state than the input state
```

## Interactions
- **task** — the formal structure that packages an action with its assignment, deadline, and completion condition
- **dependency** — the relationship that constrains which actions must precede which
- **sequence** — the operation that orders actions into a valid execution path
- **resource** — every action consumes resources; the assignment of resources to actions is what makes the plan feasible
- **assign** — the operation that binds an action to a specific executor

## Failure Modes
- **Vague actions** — "improve quality" is not an action; "add input validation to the payment form" is
- **Action inflation** — defining actions at too high a level, so no individual can see what they must actually do
- **Missing preconditions** — defining an action without identifying what must be true before it can begin
- **Orphaned actions** — actions that cannot be traced back to any goal; activity without purpose
- **Action-outcome confusion** — treating the output of an action as if it were the goal; the action produces a deliverable, not necessarily the goal

## Composes Into
- **task** — an action packaged with assignment and completion criteria
- **dependency-graph** — the map of how actions relate to each other
- **plan** — the complete set of actions organized toward goal achievement
- **work-breakdown-structure** — the hierarchical decomposition of all actions required

## uncode.it Analog
**apply** — An action is `apply`: it takes a function and applies it to the current state to produce a new state. Just as `apply(f, x)` transforms `x` by `f` to produce `f(x)`, a planning action transforms the current situation by executing a defined step to produce a new situation closer to the goal. The composition of many `apply` calls is the execution path of the plan.
