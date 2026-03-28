---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: dispatch
---

# Situational Leadership — L3 Management Primitive

## Primitive
Adapt management style (directing, coaching, supporting, delegating) to the person's developmental level on the specific task at hand.

## Role
Situational leadership (Hersey and Blanchard) is the foundational technique for calibrating management approach to individual context. Its core insight is that the right level of direction and support depends on the person's competence and commitment on the specific task — not on their general level, not on what they did yesterday on a different task. A senior engineer who is new to managing people needs directive support on management tasks while needing minimal guidance on technical ones. One-size management is always wrong for someone.

## Properties
- **Task-specific** — developmental level is assessed per task, not per person globally
- **Two-dimensional** — calibrates both direction (how much guidance to give) and support (how much emotional engagement to provide)
- **Four modes** — Directing (high direction, low support), Coaching (high direction, high support), Supporting (low direction, high support), Delegating (low direction, low support)
- **Dynamic** — a person's level on a task changes over time; management style should track it
- **Requires accurate diagnosis** — getting the wrong developmental level produces a counterproductive management response

## Behavior
```
Given: a person and a specific task, with an assessment of their competence (skill) and commitment (motivation) on that task
Apply: management style matched to their developmental level: D1→Directing, D2→Coaching, D3→Supporting, D4→Delegating
Yield: person gets what they actually need; neither micromanaged nor abandoned; capability develops faster
```

## Interactions
- **develop** — situational leadership is the technique through which development is operationalized
- **delegate** — delegation is appropriate only at D4; premature delegation to D1/D2 is abandonment
- **trust** — trust calibration is part of the developmental assessment
- **feedback-loop** — feedback style and content changes by developmental level

## Failure Modes
- **Diagnostic failure** — wrong developmental level assessment; applying Directing to a D4 is micromanagement; Delegating to a D1 is abandonment
- **Global level error** — treating a person as D4 on everything because they are excellent at their core work
- **Style rigidity** — manager has one style regardless of person and task; technique never applied
- **Level stagnation** — manager keeps someone at Coaching when they have reached Delegating; fails to develop them

## Composes Into
- **servant-leadership** — servant leadership is partly the practice of staying in the right situational mode
- **performance-management-system** — performance management requires situational calibration to work
- **remote-management** — remote contexts make developmental assessment harder; more explicit calibration needed

## uncode.it Analog
**dispatch** — Situational leadership is a dispatch table: given the developmental level of the person on the task (the key), it dispatches to the appropriate management behavior (the handler). Just as a dispatch table routes execution to the right handler based on an input value, situational leadership routes management style to the right mode based on a competence-and-commitment assessment.
