---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: map
---

# Score — L1 Assessment Primitive

## Primitive
Translate an observation or comparison into a numeric or categorical rating.

## Role
Score is the operation that translates the richness of observation and comparison into a communicable value. Scoring is a compression: the full set of evidence about a person's interview performance is reduced to a 1–5 rating. This compression is necessary for aggregation and comparison but always involves loss. Well-designed scoring systems minimize information loss while enabling valid aggregation. Scoring is also where assessor judgment most directly enters the record: the score is the number the assessor commits to, and it is the number that drives decisions. The quality of the scoring operation directly determines the quality of downstream decisions.

## Properties
- **Compressive** — scoring reduces rich evidence to a single value; the mapping must preserve the distinctions that matter
- **Scale-constrained** — scores can only be assigned within the defined scale
- **Criterion-anchored** — each score point should map to defined evidence or behavioral anchors, not just a number
- **Revisable during assessment** — a good assessor reviews their scoring before finalizing; scores can be adjusted as the full picture emerges

## Behavior
```
Given: observations and comparisons against defined criteria
Apply: map the evidence to a score point on the defined scale, anchored to behavioral definitions
Yield: a numeric or categorical rating that represents the assessed level of performance
```

## Interactions
- **rubric** — rubrics specify what evidence maps to each score level
- **calibration** — calibration ensures different assessors map evidence to the same score
- **weight** — weighting determines how scores from different criteria combine
- **aggregate** — aggregation combines scores from multiple criteria

## Failure Modes
- **Score without evidence** — assigning a score without being able to articulate what evidence supports it
- **Central tendency bias** — systematically avoiding extreme scores; compresses the useful range
- **Rubric-score disconnect** — scoring without reference to defined rubric anchors; introduces assessor idiosyncrasy
- **Premature finalization** — committing to a score before seeing the full evidence body

## Composes Into
- **aggregate** — scores from multiple criteria are aggregated into a composite
- **scorecard** — a structured aggregation of scores across weighted criteria
- **rating** — a score becomes a rating when expressed on a formal scale
- **assessment-report** — scores are the quantitative core of the assessment report

## uncode.it Analog
**map** — Score is `map`: apply a transformation function to observation output to produce a score. `map(observation, rubric_fn)` → `score`. The `rubric_fn` defines the mapping: what observation patterns correspond to what score levels. Like all `map` operations, the output type (score on a scale) is determined by the function definition. A poorly designed `rubric_fn` — one where the mapping is ambiguous, inconsistent, or badly anchored — produces scores that look like valid outputs but represent nothing reliable.
