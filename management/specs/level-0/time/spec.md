---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: timeout
---

# Time — L0 Management Primitive

## Primitive
The scheduling dimension of all work; the resource that cannot be created, only allocated.

## Role
Time is the hardest resource to manage because it is invisible, irreplaceable, and routinely treated as elastic. It is not. A team has a fixed number of person-hours per week; every commitment is a draw against that fixed account. Managers who fail to manage time effectively either overcommit their teams (burning them out and missing deadlines) or under-utilize them (wasting the organization's most valuable resource). Calendar management, meeting discipline, and realistic scheduling are not administrative chores — they are primary management responsibilities.

## Properties
- **Finite** — no amount of money, effort, or will creates more time in a fixed period
- **Non-storable** — unused time cannot be banked; the hour that passes without useful work is lost
- **Context-sensitive cost** — interruption time costs more than calendar time; attention switching is expensive
- **Horizon-variant** — near-term time is more constraining (committed, visible); far-term time is more flexible (unscheduled, negotiable)
- **Compression-resistant** — work that requires serial steps cannot be parallelized past its critical path

## Behavior
```
Given: a fixed time budget and a set of work to be sequenced
Apply: deliberate allocation of time blocks to work, protection of focus time, honest scheduling against actual capacity
Yield: work that fits in the available time; teams that are neither overloaded nor idle; deadlines that are kept
```

## Interactions
- **resource** — time is a resource; it follows the same allocation and scarcity logic as other resources
- **priority** — prioritization is ultimately a time-allocation decision; what gets time is what gets done
- **plan** — plans are time-sequenced; a plan without a time dimension is a list not a plan
- **constraint** — deadlines are time constraints; they are often the hardest constraint in the system

## Failure Modes
- **Optimistic scheduling** — plans that assume best case; no slack for delays, interruptions, learning
- **Meeting overload** — calendar filled with coordination overhead; focus time destroyed; actual work displaced
- **False urgency** — everything is treated as urgent; no triage; the genuinely time-sensitive is buried in noise
- **Time debt** — cutting corners to meet short-term schedule creates future rework that costs more time than was saved

## Composes Into
- **plan** — plans are fundamentally time-allocation structures
- **roadmap** — time-ordered sequence of goals and milestones
- **prioritize** — allocating scarce time to highest-value work

## uncode.it Analog
**timeout** — Time in management is the timeout primitive: the hard constraint that terminates execution if it is not met. Just as a timeout bounds how long an operation can run, a deadline bounds how long work can take. Unlike the timeout primitive, management time often cannot be gracefully terminated — the deadline passes and the consequences are real. The skill is setting timeouts that are realistic, not aspirational.
