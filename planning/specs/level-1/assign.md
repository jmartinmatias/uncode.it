---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply (bind function to executor)
---

# Assign — L1 Planning Primitive

## Primitive
Allocate a specific action to a specific person or resource, creating unambiguous accountability for its completion.

## Role
Assign is what converts a plan from a list of intentions to a set of commitments. An unassigned task is a task nobody is responsible for. The assign operation closes the loop between planning and execution: a task must be owned by exactly one person (not "the team"), with that person's acceptance of the commitment. Without explicit assignment, tasks default to whoever feels most pressure — the most conscientious person absorbs all the work.

## Properties
- **Singularity** — one person owns each task; shared ownership is diffused ownership
- **Acceptance** — assignment is a two-way act; the assignee must accept the commitment, not just be told about it
- **Capability match** — assignment must match the task's requirements to the assignee's skills and capacity
- **Capacity constraint** — the assignee must have capacity to take on the task; assigning to an overloaded person is not assigning, it is queueing
- **Authority alignment** — the assignee must have the authority to do the work, not just the responsibility

## Behavior
```
Given: a task with defined scope and an available resource
Apply: assignment — match task requirements to resource capabilities and capacity; bind explicitly
Yield: a task with a single owner who has accepted the commitment
```

## Interactions
- **resource** — assign depletes resource capacity; the assigned resource is no longer available for other tasks until this one completes
- **action** — assign binds an action to an executor; unbound actions are not yet planned
- **schedule** — schedule requires assignment; you cannot schedule a task in time without knowing who will do it
- **capacity-planning** — Assign feeds back into capacity tracking; cumulative assignments reveal overallocation
- **accountability** — assignment creates accountability; the assignee is responsible for the outcome

## Failure Modes
- **Multi-assignment** — assigning the same task to multiple people; "Everybody's responsibility is nobody's responsibility"
- **Capacity blindness** — assigning tasks to already-overloaded people; the task is assigned but won't be executed
- **Forced assignment** — assigning without the assignee's awareness or acceptance; produces resentment and missed commitments
- **Skill mismatch** — assigning tasks based on availability rather than capability
- **Assignment without authority** — the assignee is responsible but lacks the access, tools, or organizational authority to complete the work

## Composes Into
- **resource-plan** — the complete mapping of assignments across all tasks and people
- **capacity-planning** — assignment visibility enables capacity management
- **schedule** — assigns are the prerequisite for scheduling; you cannot schedule what has not been assigned
- **accountability** — assignment is the mechanism that creates individual accountability in a plan

## uncode.it Analog
**apply (bind function to executor)** — Assign is `apply` in the specific sense of binding a function to an executor: not just that the function exists, but that a specific runtime will execute it. Just as a thread pool assigns a runnable to a specific worker thread, the Assign operation binds a task to a specific human executor who will bring the skill and attention required to complete it.
