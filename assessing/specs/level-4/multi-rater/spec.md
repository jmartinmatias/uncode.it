---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: reduce
---

# Multi-Rater — L4 Assessment Primitive

## Primitive
Aggregate judgments from multiple assessors with defined roles; reduces individual bias; requires calibration.

## Role
The multi-rater pattern is the systematic aggregation of assessment across multiple evaluators. Its fundamental logic is statistical: any individual assessor has idiosyncratic errors, biases, and blind spots. Aggregating across multiple assessors reduces the influence of individual idiosyncrasies and produces a more reliable composite. The pattern appears across all high-stakes assessment: academic peer review, medical diagnosis confirmation, investment committee decisions, jury deliberation. The key design decisions are who assesses (which roles should be represented?), how to aggregate (average, consensus, expert override?), and how to calibrate (how do we ensure assessors are applying the same standards?).

## Properties
- **Distributed assessment** — multiple assessors each evaluate the same object
- **Calibration-requiring** — aggregation only produces valid results if assessors are calibrated to the same standard
- **Role-defined** — effective multi-rater systems define which perspective each assessor category provides
- **Aggregation-specified** — the combining rule must be explicit; different rules produce different results
- **Disagreement-revealing** — multi-rater systems can surface meaningful disagreements, not just averages

## Behavior
```
Given: a person or object to be assessed and multiple qualified assessors in defined roles
Apply: each assessor independently evaluates against defined criteria; results are aggregated using the defined rule
Yield: a composite assessment with reduced individual bias, plus disagreement patterns revealing dimensional complexity
```

## Interactions
- **calibrate** — calibration is required for multi-rater aggregation to be valid
- **aggregate** — multi-rater implements the aggregate operation across assessors
- **360-feedback** — 360 is the organizational implementation of multi-rater
- **bias** — multi-rater reduces but does not eliminate bias; some biases are shared across assessors

## Failure Modes
- **Aggregation without calibration** — averaging uncalibrated raters produces noise, not signal
- **False consensus** — social pressure produces agreement before independent scoring
- **Outlier domination** — one extreme rater dominates the aggregate
- **Role confusion** — raters providing impressions outside their observation domain

## Composes Into
- **360-feedback** — 360 is multi-rater with defined role categories
- **performance-management-system** — calibration sessions are multi-rater assessment at organizational scale
- **accreditation** — accreditation uses multi-person review teams
- **due-diligence-framework** — due diligence teams apply multi-rater judgment

## uncode.it Analog
**reduce** (over assessor perspectives) — Multi-rater is `reduce(assessor_list, combining_fn)` → `composite_assessment`. The design insight is that the `combining_fn` matters enormously: `mean` produces a different result than `min`, `consensus`, or `expert-review-override`. Each has a different implicit theory about how individual assessor errors should be handled. `mean` assumes errors are random; `consensus` assumes all perspectives must agree; `expert-override` assumes one assessor has superior judgment. The explicit `combining_fn` is the assessment theory embedded in the multi-rater design.
