---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: scheduler visualization
---

# Timeline — L2 Planning Primitive

## Primitive
Tasks placed in calendar time with explicit start dates, end dates, dependencies, and milestones; makes the plan concrete, testable, and trackable.

## Role
The timeline is what makes a plan real. Until tasks are placed in time, the plan is an intention. The timeline says: this task starts on this date, ends on this date, and is owned by this person. It creates a shared reference that every participant can consult to understand what happens when and whether execution is on track. The timeline is the primary communication artifact for project status and the primary tool for detecting schedule variance.

## Properties
- **Calendar grounding** — the timeline uses actual calendar dates, not relative days; real events (holidays, dependencies on external parties) can be incorporated
- **Dependency encoding** — the timeline shows which tasks are blocked by which predecessors; the visual representation of the dependency graph in time
- **Milestone prominence** — milestones are the most visible events in the timeline; they are the headline status indicators
- **Resource display** — a fully developed timeline shows who is doing what when; resource contention becomes visible
- **Update frequency** — the timeline must be updated as actuals are recorded; a timeline showing only planned dates without actuals is a plan, not a status

## Behavior
```
Given: sequenced tasks with duration estimates, assignments, and the dependency graph
Apply: calendar placement — schedule each task respecting dependencies and resource availability
Yield: a visual and structured representation of when each task occurs, with milestones and dependencies shown
```

## Interactions
- **schedule** — the timeline is the output of the Schedule operation; Schedule produces the timeline
- **milestone** — milestones are the major events visualized in the timeline
- **dependency-graph** — the timeline is the dependency graph placed in calendar time
- **monitor** — monitoring tracks actual completion dates against the timeline
- **critical-path-method** — the critical path is the spine of the timeline; everything else is positioned relative to it

## Failure Modes
- **Aspirational timeline** — a timeline that reflects desired dates rather than achievable dates given actual dependencies and resources
- **Static timeline** — a timeline that is created once and never updated; becomes historical fiction within weeks
- **Invisible dependencies** — a timeline that shows dates without showing which tasks depend on which others; creates false confidence
- **Over-precision** — day-level timelines for work six months out; creates false precision and enormous maintenance burden
- **Task-only timeline** — a timeline that shows tasks without milestones; no natural checkpoint structure

## Composes Into
- **project-plan** — the timeline is the visual core of a project plan
- **strategic-plan** — strategic plans have multi-year timelines at the initiative level
- **planning-toolchain** — tools like Gantt charts, Jira, and project management software are timeline visualization systems
- **integrated-planning-cycle** — the timeline is updated in each planning cycle to reflect both plans and actuals

## uncode.it Analog
**scheduler visualization** — The timeline is the `scheduler` made visible: the schedule that the scheduler computed, displayed as a Gantt chart or similar visual representation. Just as visualizing a job scheduler's queue shows which jobs run when and which are waiting on dependencies, the planning timeline shows which tasks run when and which are waiting on predecessors. The visualization doesn't add new information — it makes the schedule's structure immediately comprehensible.
