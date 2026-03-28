---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: timeout with extra margin
---

# Buffer — L1 Planning Primitive

## Primitive
Add explicit slack time or resource margin to a plan to absorb the uncertainty and variability that accurate estimation cannot eliminate.

## Role
Buffer is the planner's acknowledgment of their own limitations. Estimates are always uncertain; plans always encounter unexpected events; execution always deviates from plan. Buffer is the structural response to this reality: instead of pretending that the plan will execute exactly as estimated, reserve explicit time and resource capacity to absorb the variance that will definitely occur. Planners who do not buffer are not optimists — they are people who have not yet learned from experience.

## Properties
- **Explicit vs. hidden** — buffers should be explicit and visible, not hidden inside individual task estimates; hidden buffers get consumed before they are needed
- **Sizing** — buffer size should be proportional to uncertainty; novel work requires more buffer than routine work
- **Location** — buffer at the project level (project buffer) is more effective than buffer on every individual task (student syndrome consumes task-level buffers)
- **Ownership** — project-level buffer is owned by the project manager; individual task buffers are owned by the task owner and therefore spent on anything
- **Protection function** — buffer's purpose is to protect the completion date, not to be spent on scope creep

## Behavior
```
Given: a schedule with estimated task durations and known uncertainty
Apply: buffer calculation — estimate variability per task, aggregate at the appropriate level, add to schedule
Yield: a schedule with explicit buffer time that makes the completion date achievable rather than optimal-case
```

## Interactions
- **estimate** — buffer compensates for estimation error; the less reliable the estimates, the more buffer is needed
- **uncertainty** — buffer is the scheduled response to uncertainty; more uncertainty requires more buffer
- **schedule** — buffer is incorporated into the schedule; without buffer, the schedule is the best-case scenario
- **critical-chain** — the project management technique that optimizes buffer placement for maximum protection
- **risk** — buffer absorbs the time impact of risk materialization; it is a form of contingency for schedule risk

## Failure Modes
- **Parkinsons Law** — work expands to fill the time available; task-level buffer gets fully consumed regardless of actual need
- **Student syndrome** — buffer at task level gets deferred until the last moment, then there is no time to use it
- **Buffer elimination under pressure** — schedule compression removes buffer to hit a desired date, then the date is missed anyway
- **Insufficient buffer** — adding buffer as a gesture rather than sizing it to the actual uncertainty
- **Buffer as scope creep enabler** — buffer consumed by scope additions rather than uncertainty absorption

## Composes Into
- **schedule** — buffer is incorporated into the schedule to produce a realistic timeline
- **project-plan** — plans without buffer are aspirational documents
- **critical-chain** — the technique that systematically optimizes buffer placement
- **contingency** — buffer is time-based contingency; contingency is scope-based buffer

## uncode.it Analog
**timeout with extra margin** — Buffer is `timeout` with added margin: instead of setting the timeout at exactly the expected duration, you set it 20-50% longer to account for variance. Just as a well-designed system sets its timeout at p95 latency rather than median latency, a well-designed plan sets its deadline at the p80 completion estimate rather than the median estimate.
