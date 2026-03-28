---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: map
---

# Calibrate — L1 Assessment Primitive

## Primitive
Align multiple assessors to the same standard through shared examples and discussion.

## Role
Calibration is the primary mechanism for converting subjective judgment into reliable assessment. It operates by bringing assessors together to score the same examples — videos, writing samples, interview transcripts — and then comparing results, resolving disagreements, and establishing shared understanding of what each score level means. Calibration does not eliminate judgment; it aligns judgment across assessors so that the score assigned to a candidate reflects the evidence, not the particular assessor. In large-scale assessment systems (testing organizations, accreditation bodies, performance management cycles), calibration is a periodic ritual that maintains the validity of the process. Without it, assessor drift systematically degrades reliability over time.

## Properties
- **Example-anchored** — calibration requires concrete exemplars, not just abstract discussion of standards
- **Iterative** — calibration is not a one-time event; assessor drift requires ongoing recalibration
- **Discrepancy-revealing** — calibration is most valuable when it surfaces large disagreements; consensus too quickly is a warning sign
- **Training-complete** — calibration includes both alignment and understanding of why the anchors mean what they mean

## Behavior
```
Given: a set of assessors and a collection of exemplar performances at defined levels
Apply: independently score exemplars, compare results, discuss discrepancies, establish shared interpretation
Yield: a set of calibrated assessors who apply the same scoring standard, with documented anchor examples
```

## Interactions
- **reliability** — calibration directly improves inter-rater reliability
- **calibration-set** — the collection of exemplar performances used as calibration anchors
- **bias** — calibration surfaces and corrects for individual assessor bias
- **rubric** — rubrics are the primary calibration tool; calibration makes rubrics operational
- **behavioral-anchored-rating-scale** — the technique most explicitly designed to enable calibration

## Failure Modes
- **Anchor creep** — the shared examples drift from the original standards over time
- **Dominant assessor effect** — one assessor's interpretation becomes the de facto standard through social pressure
- **Agreement without understanding** — assessors converge on scores without understanding why, making future calibration fragile
- **One-time calibration** — calibrating at the start of an assessment cycle without recalibrating at intervals

## Composes Into
- **calibration-set** — the artifact produced by calibration; the exemplar library
- **reliability** — calibration is the primary operational mechanism for inter-rater reliability
- **performance-management-system** — calibration sessions are a designed component of PM cycles
- **certification-system** — certifying bodies depend on calibrated assessors for valid scoring

## uncode.it Analog
**map** (normalizing) — Calibration is `map` over a population of assessors, applying a normalization function that transforms each assessor's `compare` function to share the same reference frame. Before calibration: `[assessor_A.compare, assessor_B.compare, assessor_C.compare]` each returns different values for the same input. After calibration: `map(assessors, normalize(standard_examples))` produces a set of assessors whose `compare` functions are aligned. The normalization function is defined by the calibration anchors — the concrete examples that embody each score level.
