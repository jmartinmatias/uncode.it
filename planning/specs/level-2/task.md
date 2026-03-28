---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: apply call with defined result
---

# Task — L2 Planning Primitive

## Primitive
A discrete, assignable unit of work with a clear completion condition, duration estimate, and single owner; the execution atom of a plan.

## Role
The task is where planning meets execution. Every plan, however strategic, ultimately resolves into individual tasks that specific people do in specific time blocks. The task is the unit of accountability, the unit of estimation, and the unit of scheduling. A good task description is clear enough that the assignee knows exactly what "done" means without needing to ask. A plan is only as executable as its tasks are well-formed.

## Properties
- **Assignability** — a task belongs to one person; "team responsibility" is not a task assignment
- **Completeness criteria** — every task has a definition of done that is binary and verifiable
- **Duration estimate** — every task has an estimated duration with stated assumptions; unestimated tasks cannot be scheduled
- **Traceability** — every task traces to a parent goal or deliverable; orphaned tasks are waste indicators
- **Granularity** — tasks should be sized so they complete within a single planning period; tasks that span weeks without visible progress become invisible risks

## Behavior
```
Given: a decomposed unit of work from the work breakdown structure
Apply: task structuring — assign owner, define completion criteria, estimate duration, identify predecessors
Yield: a fully specified task ready to be scheduled and executed
```

## Interactions
- **action** — a task is a structured action; the task structure packages the action with all the metadata needed to execute it
- **milestone** — tasks aggregate into deliverables; completed deliverables satisfy milestones
- **assign** — the assign operation creates the binding between task and owner
- **dependency** — tasks have predecessor and successor relationships
- **backlog** — tasks not yet scheduled live in the backlog

## Failure Modes
- **Vague completion criteria** — "complete the design" is not a task; "deliver wireframes for login flow, approved by product" is
- **Task inflation** — tasks that contain weeks of undifferentiated work; actually projects masquerading as tasks
- **Multi-owner tasks** — assigning a task to a team means nobody owns it; individual accountability requires individual ownership
- **Orphaned tasks** — tasks that cannot be traced back to any goal or deliverable
- **Evergreen tasks** — tasks that are never completed because the work is ongoing by nature; should be processes, not tasks

## Composes Into
- **work-breakdown-structure** — the hierarchical collection of all tasks in the project
- **timeline** — tasks are the units placed in the timeline
- **plan** — plans are composed of tasks at the execution level
- **backlog** — unscheduled tasks populate the backlog

## uncode.it Analog
**apply call with defined result** — A task is an `apply` call with a defined expected `result`: not just the transformation, but the specific output that confirms completion. Just as a function application produces a specific return value that can be tested against expectations, a task produces a specific deliverable that can be checked against completion criteria. A task without defined completion criteria is a function with no return type specification.
