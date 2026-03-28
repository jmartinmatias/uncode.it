---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: guard
---

# Rubric — L2 Assessment Primitive

## Primitive
A structured set of criteria with defined performance levels for each; the primary assessment design tool.

## Role
A rubric is the central artifact of principled assessment. It makes three things explicit: what is being assessed (criteria), what counts as different levels of performance (descriptions), and how different criteria relate to each other (weighting). A well-designed rubric transforms subjective judgment into calibrated evaluation. The rubric is a shared mental model: assessors, assessed persons, and decision-makers all orient to the same artifact. It is also the primary equity tool in assessment: when criteria and levels are public and explicit, bias is harder to exercise and easier to detect. The difference between a rubric and a checklist is that a rubric describes performance at multiple levels; a checklist only checks presence or absence.

## Properties
- **Multi-criteria** — rubrics contain multiple criteria; single-criterion rubrics are scorecards with one row
- **Multi-level** — each criterion has defined descriptions at multiple performance levels (typically 3–5)
- **Behaviorally anchored** — the most useful rubrics describe observable behaviors at each level, not just abstract qualities
- **Weighted** — criteria carry explicit or implicit weights in the overall judgment
- **Pre-specified** — rubrics must exist before assessment; they cannot be designed around the evidence

## Behavior
```
Given: a set of criteria relevant to the assessment purpose
Apply: define 3–5 performance levels for each criterion with behavioral descriptions
Yield: a structured evaluation instrument that enables consistent, evidence-based judgment across assessors
```

## Interactions
- **criterion** — rubrics organize criteria into an assessment structure
- **standard** — rubric levels operationalize the standard for each criterion
- **calibration-set** — calibration sets anchor rubric levels with concrete examples
- **behavioral-anchored-rating-scale** — BARS is a rubric where each level is defined by specific observable behaviors
- **scorecard** — a scorecard aggregates rubric scores across criteria

## Failure Modes
- **Vague descriptors** — rubric levels described in subjective language that different assessors interpret differently
- **Level compression** — descriptions at adjacent levels are nearly identical; assessors cannot discriminate
- **Criterion overload** — too many criteria for assessors to evaluate simultaneously; reliability drops
- **Rubric-only calibration** — distributing rubrics without calibration sessions; rubrics read differently by different people
- **Post-assessment rubric construction** — building the rubric around the evidence available rather than what matters

## Composes Into
- **scorecard** — rubric scores aggregate into a scorecard
- **behavioral-anchored-rating-scale** — BARS is a specific type of rubric with behavioral level anchors
- **assessment-report** — rubric scores with evidence summaries form the core of the report
- **competency-framework** — competency frameworks are rubrics organized by domain and role

## uncode.it Analog
**guard** (structured, graduated) — A rubric is a set of graduated `guard` conditions: instead of binary pass/fail, the rubric defines graduated levels of meeting the condition. Each criterion is a `guard` with multiple branches: `guard_level_1 | guard_level_2 | guard_level_3 | guard_level_4`. The whole rubric is a composition of these graduated guards, and the final judgment is the product of running evidence through all of them. A rubric without defined level anchors is a `guard` with an undefined predicate: it looks like structure but behaves like intuition.
