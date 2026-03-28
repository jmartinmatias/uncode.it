---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: queue
---

# Backlog — L2 Planning Primitive

## Primitive
The priority-ordered list of future work that has been identified and approved but not yet scheduled; the reservoir from which planned actions are drawn.

## Role
The backlog is the bridge between strategic planning and execution. It collects all identified work that is worth doing, prioritizes it, and serves as the queue from which each planning cycle draws its work. A well-maintained backlog is the most visible expression of the organization's priorities: what is at the top reflects what matters most; what is buried at the bottom reflects what has been deprioritized. The backlog is a living artifact — it is continuously refined, reprioritized, and groomed.

## Properties
- **Priority ordering** — the backlog is always ordered; the top item is the most important unscheduled work
- **Completeness** — the backlog should capture all identified future work; work that is not in the backlog will not be planned
- **Refinement** — items near the top should be fully elaborated (estimated, detailed, ready to execute); items further down can remain high-level
- **Grooming discipline** — backlogs that are not regularly groomed become cluttered with stale items; regular pruning maintains signal
- **Size management** — infinite backlogs signal that nothing is ever cancelled; a healthy backlog reflects realistic capacity

## Behavior
```
Given: a set of identified future work items at various levels of elaboration and priority
Apply: priority ordering — rank by value, urgency, and strategic alignment; remove completed and cancelled items
Yield: an ordered queue that is the input to each planning cycle's scheduling process
```

## Interactions
- **prioritize** — Prioritize is the operation that orders the backlog; the backlog is what Prioritize operates on
- **defer** — deferred items go to the backlog for future scheduling
- **cancel** — items that are no longer valuable are removed from the backlog
- **schedule** — scheduling pulls items from the top of the backlog into the current planning period
- **task** — the backlog contains tasks at varying levels of decomposition

## Failure Modes
- **Infinite backlog** — backlogs that grow without bound; items added but never cancelled; signal that prioritization is not working
- **Stale backlog** — items that were added months or years ago and never re-evaluated; zombie work consuming mental overhead
- **Hidden backlog** — work that exists outside the backlog in individual to-do lists, email threads, or verbal commitments
- **Unrealistic backlog** — a backlog containing ten years of work for a team with capacity for one year; creates false impressions
- **Backlog as dumping ground** — using the backlog to say "yes" to requests without actually committing; all requests go in, none come out

## Composes Into
- **project-plan** — the project backlog is organized into sprints or phases by the planning process
- **portfolio-planning** — portfolio prioritization determines which backlog items receive resources
- **adaptive-planning** — adaptive planning relies on a well-maintained backlog as the primary planning tool
- **capacity-planning** — comparing backlog size and complexity to available capacity reveals planning feasibility

## uncode.it Analog
**queue** — The backlog is a `queue`: a FIFO (or priority-ordered) structure where items are added and consumed in priority order. Just as a task queue holds pending work for workers to consume when capacity is available, the planning backlog holds pending work for planning cycles to schedule when team capacity is available. Items enter at the back (or by priority insertion) and exit from the front as they are scheduled.
