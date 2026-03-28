---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: timeout
---

# Time — L0 Planning Primitive

## Primitive
The dimension in which all plans unfold; the one resource that cannot be stored, borrowed, or replenished — it moves in one direction at a constant rate regardless of what the planner does.

## Role
Time is what makes planning necessary. If there were no time pressure, every goal could be achieved eventually through random search. Time is also what makes planning hard: the future is uncertain, but we must commit to actions before the uncertainty resolves. The planner's fundamental challenge is managing the tension between the time available and the information that will only be available later. Every plan is a bet that the chosen sequence of actions will reach the goal before time runs out.

## Properties
- **Unidirectionality** — time moves forward only; there is no undo in planning, only revision going forward
- **Constant rate** — time passes at the same rate regardless of what the planner does or how urgent the situation; urgency cannot accelerate the clock
- **Irreversibility** — time spent cannot be recovered; an hour allocated to the wrong task is gone
- **Scarcity differentiation** — time is equally scarce for everyone, but not equally available; attention and energy within time are more limited than the raw hours
- **Deadline pressure** — as time runs out, options collapse; the planner who waits too long loses the ability to course-correct

## Behavior
```
Given: a goal to be achieved and a set of actions required
Apply: time allocation — estimate durations, place actions in sequence, identify when the goal is reachable
Yield: a timeline that shows whether the goal can be achieved before the horizon
```

## Interactions
- **horizon** — the horizon defines how much time the plan has; time + horizon together determine what is feasible
- **schedule** — the operation that places actions in time
- **deadline** — the external forcing function on time; a point by which the goal must be achieved
- **buffer** — the explicit reserve of time built in to absorb uncertainty about how long actions will take
- **critical-path-method** — the technique that identifies the minimum time required to complete the project

## Failure Modes
- **Planning fallacy** — systematic underestimation of time required; humans consistently underestimate duration
- **Student syndrome** — deferring work until the deadline, then executing under maximum time pressure
- **False urgency** — treating everything as urgent, which paradoxically makes nothing get done faster
- **Ignoring lead time** — failing to account for the time required before action can begin (procurement, approvals, preparation)
- **Parallel time confusion** — believing tasks can be parallelized when they have serial dependencies

## Composes Into
- **timeline** — the structure that places actions in calendar time
- **schedule** — the operation that assigns actions to time slots
- **critical-path-method** — the technique that identifies the minimum time path through the project
- **horizon** — the boundary of the planning window

## uncode.it Analog
**timeout** — Time in planning maps directly to `timeout`: the hard boundary on all execution. Just as a timeout kills a process that has not completed within the allowed window, a planning horizon terminates relevance for anything that cannot be accomplished before it. And just as timeout-aware code must be written differently than code that assumes infinite time, good plans are written with explicit time-consciousness at every level.
