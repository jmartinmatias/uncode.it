---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: pipe
---

# Roadmap — L2 Management Primitive

## Primitive
A time-ordered sequence of goals and milestones that makes the future visible, communicable, and negotiable.

## Role
The roadmap is a plan made legible to stakeholders. It is not a detailed schedule — it is the higher-level shape of where the team or product is going and when major outcomes will be achieved. The roadmap serves two functions simultaneously: it aligns the team on what is coming so they can prepare, and it creates a negotiable artifact that stakeholders can challenge and managers can defend. A roadmap that is never challenged is probably not being used; a roadmap that is constantly overridden is not functioning as a coordination mechanism.

## Properties
- **Time-ordered** — outcomes are arranged on a timeline; the future is visible at the right level of granularity
- **Outcome-oriented** — shows what will be achieved, not every task that will be done to achieve it
- **Uncertainty-honest** — near-term items are more committed; far-term items are directional; good roadmaps signal this
- **Stakeholder-legible** — readable by people who are not doing the work; serves the external communication function
- **Living** — roadmaps change as context changes; a static roadmap is a historical document, not a planning tool

## Behavior
```
Given: a direction, a set of prioritized outcomes, and a time horizon
Apply: arrangement of outcomes in time order with appropriate commitment level; communication to relevant stakeholders
Yield: shared understanding of what is coming and when; capacity for stakeholders to plan around it; visible basis for trade-off conversations
```

## Interactions
- **plan** — roadmap is the stakeholder-facing form of the plan; more abstract than the internal operational plan
- **direction** — roadmap is direction made concrete in time; it shows the path, not just the destination
- **priority** — roadmap reflects and communicates prioritization; what is on the roadmap is what was prioritized
- **planning-system** — the planning system produces roadmaps as one of its primary outputs

## Failure Modes
- **Commitment creep** — all items treated as committed regardless of distance in time; no negotiability
- **Task-level roadmap** — so detailed it becomes a Gantt chart; loses the higher-level shape and communicability
- **Wishful roadmap** — aspirational without resource grounding; items cannot actually be achieved in the time shown
- **Frozen roadmap** — not updated when context changes; becomes a historical document masquerading as a plan

## Composes Into
- **planning-system** — roadmap is a primary output of the planning system
- **planning system** — roadmaps are coordinated across teams in the planning system
- **agile-management** — in agile contexts the roadmap is more probabilistic and the near-term is more concrete

## uncode.it Analog
**pipe made explicit** — A roadmap is a pipe made visible to stakeholders: it shows the ordered sequence of operations that will transform the current state into the desired future state. Just as a pipe defines the order of transformations, a roadmap defines the order of outcomes. The difference from an internal plan is legibility — the pipe is exposed, annotated, and made negotiable for the people who depend on its outputs.
