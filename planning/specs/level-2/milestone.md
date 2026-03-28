---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: guard in a pipe
---

# Milestone — L2 Planning Primitive

## Primitive
A significant checkpoint marking completion of a phase or major deliverable; binary — either achieved or not — with a defined date and clear completion criteria.

## Role
Milestones punctuate plans. They create forced synchronization points where all parties confirm that a phase is truly complete before proceeding to the next. Without milestones, work becomes a continuous blur where it is never clear whether progress is on track until the final deadline arrives and the result is not what was expected. Milestones also create natural moments for plan review: have the assumptions that were made at the start of this phase held up? Should the next phase proceed as planned?

## Properties
- **Binary completion** — a milestone is either achieved or not; there is no "80% complete" milestone; partial completion means the milestone has not been reached
- **Defined criteria** — every milestone must have explicit completion criteria; "done enough to proceed" is not a milestone
- **Date-bound** — milestones have dates; the gap between planned date and actual date is schedule variance
- **Gate function** — milestones gate subsequent work; you do not proceed to Phase 2 until Phase 1's milestone is met
- **Visibility** — milestones are visible to all stakeholders; they are the primary communication mechanism for plan health

## Behavior
```
Given: a phase of work with a set of deliverables
Apply: gate check — have all completion criteria been met?
Yield: milestone achieved (proceed to next phase) or not achieved (assess and resolve)
```

## Interactions
- **plan** — milestones structure the plan into phases; they are the checkpoints embedded in the plan
- **timeline** — milestone dates are the most visible elements of the timeline
- **monitor** — monitoring tracks progress toward milestones; milestones are the primary monitoring checkpoints
- **dependency** — milestones create explicit dependencies between phases; subsequent work cannot begin until the milestone gates open
- **critical-path-method** — milestones are the nodes on the critical path that mark phase boundaries

## Failure Modes
- **Soft milestones** — milestones that are considered achieved even when completion criteria are partially met; removes the gate function
- **Milestone proliferation** — too many milestones fragments attention and creates reporting overhead without proportional benefit
- **Missing completion criteria** — milestones without explicit criteria invite political declaration of completion
- **Date-only milestones** — milestones defined only by date without deliverable criteria; dates can be met while deliverables are incomplete
- **Milestone skipping** — advancing past a missed milestone to "catch up"; the missed milestone contained information that should have triggered plan review

## Composes Into
- **timeline** — milestones are the major events in the timeline
- **project-plan** — project plans are structured around milestone phases
- **critical-path-method** — the critical path connects milestones through the dependency network
- **integrated-planning-cycle** — milestone reviews are the moments when the plan is formally evaluated and updated

## uncode.it Analog
**guard in a pipe** — A milestone is a `guard` in a pipeline: a checkpoint that must return true before execution proceeds. Just as a `guard` in a function checks a precondition and stops execution if it is not satisfied, a planning milestone checks whether the work of a phase is truly complete before proceeding to the next phase. The guard prevents the pipeline from proceeding with bad data — the milestone prevents the project from proceeding with incomplete foundations.
