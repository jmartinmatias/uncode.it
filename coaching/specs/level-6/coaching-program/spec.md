---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: compose
---

# Coaching-Program — L6 Coaching Primitive

## Primitive
Multi-session arc with defined structure, intake, milestone check-ins, completion.

## Role
A coaching program is the system within which a coaching engagement is delivered. It transforms the individual session from an isolated conversation into a structured developmental arc with clear beginning, middle, and end. The program defines: how many sessions, at what cadence, with what milestones, how progress is assessed, how the relationship concludes. Programs create accountability at the structural level — both the coach and coachee know what they committed to and can measure how they're doing.

## Properties
- **Structured** — defined session count, cadence, and milestone reviews
- **Bounded** — has a start date, end date, and a clear completion condition
- **Staged** — typically includes intake, main work, and completion phases
- **Reviewable** — includes milestone check-ins where progress against the goal-frame is assessed
- **Contextualizable** — can be individual, group, team, or organization-wide

## Behavior
```
Given: a coaching engagement with a defined scope and timeline
Apply: structured arc with intake (contracting), main work (sessions), milestones (reviews), and completion
Yield: a coherent developmental experience with accountability structures and a recognizable arc
```

## Interactions
- **coaching-contract** — the program is built on and formalizes the coaching contract
- **developmental-arc** — the program structure is the formal instantiation of the developmental arc
- **measurement-system** — program outcomes are measured; the program provides the structure for data collection
- **completion** — programs have defined completion conditions and rituals
- **internal-coaching-program** — organizational programs are systems of individual programs

## Failure Modes
- **Program-over-person** — following the program structure at the expense of what the coachee actually needs
- **Milestone theater** — milestone reviews are formal checkpoints rather than genuine assessment
- **Cadence rigidity** — adhering to session schedule even when the cadence no longer serves the coachee
- **Completion as endpoint** — treating the last session as completion rather than designing the completion experience

## Composes Into
- **internal-coaching-program** — organizational programs are composed of individual coaching programs
- **coaching-culture** — systematic deployment of coaching programs builds organizational coaching capacity

## uncode.it Analog
**compose** — A coaching program is a `compose` of phases that execute in sequence: intake → main work → milestones → completion. The output of each phase is the input to the next. The composition produces a coherent developmental arc that no individual session could produce alone.
