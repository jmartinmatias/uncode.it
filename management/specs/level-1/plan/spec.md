---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: pipe
---

# Plan — L1 Management Primitive

## Primitive
Sequence activities, allocate resources, and set milestones toward an outcome.

## Role
Planning is the operation that translates a desired outcome into an ordered sequence of work with assigned resources and checkpoints. Without planning, work is reactive — responding to what happens rather than driving toward what should happen. A plan is not a prediction of the future; it is a commitment to a sequence of actions that assumes a model of the future, and which gets updated as that model is proved right or wrong. The plan is less important than the planning — the act of thinking through sequence, dependencies, and resource needs reveals problems before they become crises.

## Properties
- **Sequenced** — activities are ordered; dependencies are identified; what must happen before what else is explicit
- **Resourced** — each activity has assigned resources (who, how long, what tools) or the plan is a wish list
- **Milestoned** — checkpoints exist to verify progress and enable adjustment; a plan with no checkpoints cannot be managed
- **Modifiable** — plans should be designed to be updated; a plan that cannot change is a liability not an asset
- **Horizon-appropriate** — near-term plans are detailed; far-term plans are directional; wrong granularity wastes effort

## Behavior
```
Given: a desired outcome, available resources, and a time horizon
Apply: decomposition of the outcome into activities, ordering by dependency, resource assignment, milestone definition
Yield: a sequenced action plan that a team can execute, track, and adjust as reality diverges from assumption
```

## Interactions
- **priority** — planning sequences prioritized work; prioritization happens before planning
- **resource** — planning allocates resources; plans without resource allocation are aspirational
- **time** — plans are time-structured; milestones are time-anchored
- **roadmap** — roadmap is the externalized, negotiable form of a plan at a given level

## Failure Modes
- **Plans detached from reality** — built in isolation without input from people doing the work; wrong estimates, missing dependencies
- **Gantt-chart theater** — detailed plans that nobody follows because the environment moves too fast
- **No slack** — plans that assume 100% capacity; any disturbance causes cascade failures
- **Failure to update** — plan treated as commitment rather than model; organization follows the plan into known failure

## Composes Into
- **roadmap** — the externalized, stakeholder-facing form of a plan
- **planning-system** — org-wide system that produces coordinated plans across teams
- **OKR** — planning instrument that separates goal (Objective) from measurement of achievement (Key Results)

## uncode.it Analog
**pipe** — A plan is a pipe: an ordered sequence of operations where the output of each step feeds the input of the next. Just as a pipe composes functions in sequence, a plan composes activities in dependency order. Pipeline failures propagate forward: an activity that cannot complete blocks everything downstream. Good plans, like good pipes, have error handling at each stage.
