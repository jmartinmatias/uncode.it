---
reviewed: 2026-03-28
level: L8
type: evolution
uncode_analog: code review and pair programming for the planning process
---

# Participatory Planning — L8 Planning Primitive

## Primitive
Involve the people who will execute the plan in creating it; the people doing the work have the most accurate information about what the work requires, and their participation improves both estimate accuracy and commitment to execution.

## Role
Participatory planning is the evolution from planning-as-expert-exercise to planning-as-collaborative-process. Traditional planning concentrates plan creation in a small group with authority (management, PMO, strategy consultants) who then communicate the plan to executors. This model consistently underestimates complexity (experts don't know what they don't know about execution detail), underestimates commitment needs (executors didn't agree to the plan), and misses local knowledge (only the people doing the work know the real constraints). Participatory planning solves all three by including executors in plan creation.

## Properties
- **Executor participation** — the people who will do the work participate in defining how the work will be done and how long it will take
- **Local knowledge access** — participatory planning accesses knowledge that only executors have: real constraints, real dependencies, real risks
- **Commitment generation** — plans that executors helped create generate genuine commitment, not compliance
- **Estimation accuracy** — estimates from people who will do the work are more accurate than estimates from people who will manage it
- **Time investment** — participatory planning takes longer than top-down planning; the investment is repaid in accuracy and commitment

## Behavior
```
Given: a planning problem requiring execution by a team
Apply: participatory process — involve executors in goal definition, work decomposition, estimation, risk identification, and sequencing
Yield: a plan with higher-quality estimates, better risk coverage, and genuine executor commitment
```

## Interactions
- **bottom-up-planning** — participatory planning is the process form of bottom-up planning
- **estimate** — participatory estimation (planning poker, group estimation) produces more accurate estimates with higher commitment
- **pre-mortem** — the pre-mortem is a participatory technique that surfaces executor concerns
- **adaptive-planning** — adaptive planning relies on team participation in each sprint planning cycle
- **assumption-surfacing** — executors often know which assumptions are wrong before managers do

## Failure Modes
- **Participatory theater** — including executors in workshops but using top-down plans anyway; destroys trust and future participation
- **Consensus trap** — seeking consensus on everything; some decisions require authority, not consensus
- **Time cost undervaluation** — failing to account for the time cost of broad participation; can be significant for large teams
- **Executor scope limitation** — including executors only in task-level planning while strategic decisions remain closed; limits the value of participation
- **False participation** — the outcome is predetermined; participation is ceremonial; executors recognize this immediately

## Composes Into
- **bottom-up-planning** — participatory planning is the process for bottom-up
- **adaptive-planning** — agile sprint planning is participatory by design
- **planning-is-for-humans** — participatory planning is the most direct expression of this philosophy
- **integrated-planning-cycle** — participatory elements should be designed into each level of the planning cycle

## uncode.it Analog
**code review and pair programming for the planning process** — Participatory planning applies the same principle as code review and pair programming: the people actually doing the work catch problems that solo authorship misses, and the act of explaining work to collaborators surfaces assumptions and errors. Just as pair programming produces fewer bugs than solo programming, participatory planning produces fewer planning errors than solo expert planning.
