---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: make implicit dependencies explicit before compiling
---

# Assumption Surfacing — L4 Planning Primitive

## Primitive
Make all assumptions explicit before committing to a plan; the discipline of discovering and documenting what is being treated as true without verification before those hidden conditions can cause undetected failure.

## Role
Assumption surfacing is the habit that separates experienced planners from novices. Novice planners build plans that implicitly assume many things are true (the vendor will deliver on time, the technology will work as expected, the team will be available) without acknowledging these as assumptions. When any assumption is violated, the plan fails without a clear explanation of why. Experienced planners spend time before commitment asking "what are we assuming here?" and documenting every answer. The act of surfacing makes assumption violations detectable.

## Properties
- **Pre-commitment timing** — assumption surfacing must occur before commitment; post-commitment it is too late to revise the plan's structure
- **Social technology** — surfacing hidden assumptions requires a facilitation technique that creates psychological safety; people resist admitting assumptions because it feels like admitting doubt
- **Comprehensive aspiration** — the goal is to surface all load-bearing assumptions; completeness is more important than speed
- **Criticality assessment** — not all assumptions are equally dangerous; surfacing must be followed by assessment of which assumptions most threaten the plan if violated
- **Owner assignment** — each surfaced assumption needs an owner who will monitor whether it remains valid

## Behavior
```
Given: a plan that is approaching commitment
Apply: structured assumption surfacing — facilitate the team to articulate "what are we assuming is true that we have not verified?"
Yield: an assumption log with all identified assumptions, their criticality, owners, and monitoring plan
```

## Interactions
- **assumption** — assumption surfacing produces assumption atoms that populate the assumption log
- **assumption-log** — the structure that captures assumption surfacing output
- **pre-mortem** — the pre-mortem is a technique that surfaces assumptions through failure imagination
- **commit** — assumption surfacing is a prerequisite for responsible commitment; you should not commit to a plan with unexamined assumptions
- **risk-register** — surfaced assumptions that are likely to be wrong become risks

## Failure Modes
- **Social inhibition** — team members avoid surfacing assumptions because they feel it signals distrust of the plan
- **Superficial surfacing** — articulating only the obvious, low-risk assumptions while leaving the dangerous ones implicit
- **Surfacing without management** — documenting assumptions but not monitoring them; defeats the purpose
- **One-time practice** — surfacing assumptions at kickoff but not revisiting them as conditions change
- **Assumption proliferation** — attempting to surface every possible assumption; overwhelming the team with a 200-item list that cannot be managed

## Composes Into
- **assumption-log** — the output structure of assumption surfacing
- **risk-register** — surfaced assumptions that are likely to be violated become risk register entries
- **pre-mortem** — the pre-mortem is the failure-imagination complement to assumption surfacing
- **commit** — a responsible commitment process includes assumption surfacing

## uncode.it Analog
**make implicit dependencies explicit before compiling** — Assumption surfacing is the planning equivalent of explicit dependency declaration: before the plan executes, make all hidden dependencies visible. Just as a module system requires explicit imports to make dependencies clear before compilation (preventing "it works on my machine" failures from implicit global state), assumption surfacing requires explicit documentation of all conditions the plan depends on before commitment — preventing "it should have worked" failures from implicit assumption violations.
