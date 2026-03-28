---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: scheduler
---

# Schedule — L1 Planning Primitive

## Primitive
Place sequenced, assigned actions in calendar time given dependencies, resource availability, and external constraints to produce a timeline with specific start and end dates.

## Role
Schedule is where the plan becomes concrete and testable. Until actions are placed in time, the plan is still an intention. Scheduling requires reconciling three things that rarely align neatly: the logical sequence of work, the availability of assigned resources, and the external constraints of deadlines and events. The result is a timeline that makes promises — specific work will be done by specific dates. Those promises can then be tracked, and variance can be measured.

## Properties
- **Sequence respect** — schedule must honor all dependencies; no action can be scheduled before its predecessors are complete
- **Resource feasibility** — scheduled actions must not require more from a resource than is available in the same time period
- **Granularity matching** — the scheduling granularity should match the horizon; daily scheduling for next two weeks, weekly for next quarter
- **Buffer inclusion** — schedules without buffers are optimistic; realistic schedules include explicit buffer time
- **Living document status** — schedules must be updated as actuals diverge from plan; a schedule that is never updated is not a schedule, it is a wish document

## Behavior
```
Given: sequenced actions with estimates, assignments, and resource availability
Apply: placement in calendar time — respect dependencies, avoid resource conflicts, add buffers
Yield: a timeline with start dates, end dates, assigned owners, and explicit milestones
```

## Interactions
- **sequence** — schedule applies sequence to calendar time; sequence is logical, schedule is temporal
- **estimate** — task durations from estimates are the inputs that schedule uses to fill the calendar
- **assign** — schedule requires assignments; a task without an owner cannot be placed in the owner's calendar
- **buffer** — explicit buffers must be incorporated into the schedule
- **milestone** — milestones are the checkpoints embedded in the schedule

## Failure Modes
- **Schedule compression** — compressing the schedule by removing buffers and dependencies to hit a desired date
- **100% utilization** — scheduling people at full capacity with no slack for overhead, context-switching, or unexpected work
- **Sequential assumption** — scheduling all tasks serially when many could be parallel
- **Stale scheduling** — creating a schedule and never updating it; the schedule diverges from reality within weeks
- **External dependency blindness** — creating a schedule that depends on external parties meeting dates without confirming those dates

## Composes Into
- **timeline** — the schedule produces the timeline; they are the same artifact at different levels of abstraction
- **project-plan** — a project plan includes a schedule as a core component
- **critical-path-method** — the technique that optimizes the schedule by identifying which tasks determine completion date
- **resource-leveling** — the technique that adjusts the schedule to smooth resource demand

## uncode.it Analog
**scheduler** — Schedule is the `scheduler` primitive: it takes a set of tasks with constraints and places them in time. Just as a job scheduler allocates CPU time across competing processes while respecting priorities and resource limits, the planning Schedule operation allocates calendar time across tasks while respecting dependencies, resource availability, and deadlines.
