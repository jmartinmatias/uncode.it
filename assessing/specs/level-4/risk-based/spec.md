---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: guard
---

# Risk-Based — L4 Assessment Primitive

## Primitive
Prioritize assessment effort on highest-stakes or highest-risk areas; not everything requires the same depth.

## Role
The risk-based pattern is the application of proportionality to assessment design: the depth, rigor, and frequency of assessment should be proportional to the consequences of errors. A risk that could cause catastrophic organizational or human harm warrants deep, frequent, rigorous assessment. A low-stakes process warrants lighter-touch review. This pattern is foundational in financial regulation, food safety, aviation, and quality management — domains where the consequences of assessment failure are severe enough that assessment resource allocation is itself a critical decision. In organizational assessment, the risk-based pattern answers: which roles warrant work-sample testing? Which compliance areas need third-party audit? Which decisions warrant due-diligence assessment?

## Properties
- **Proportionality** — depth of assessment is proportional to the magnitude of possible harm
- **Risk-prioritized** — highest-risk areas receive the most rigorous assessment
- **Dynamic** — as risk levels change, assessment intensity changes
- **Efficient** — by focusing resources where risk is highest, overall assessment quality improves
- **Explainable** — the risk-based rationale for assessment intensity should be documentable

## Behavior
```
Given: a set of areas or decisions requiring assessment
Apply: evaluate the probability and magnitude of harm from assessment error in each area
Yield: an assessment plan that allocates depth proportionally to risk
```

## Interactions
- **risk-assessment** — risk-based is the pattern; risk-assessment is the specific technique
- **due-diligence-framework** — due diligence is risk-based assessment before major decisions
- **compliance-assessment** — compliance assessment is risk-based by regulatory design
- **continuous-vs-periodic** — risk-based assessment may require continuous monitoring for highest-risk areas

## Failure Modes
- **Uniform intensity** — applying the same assessment depth to all areas regardless of risk
- **Risk underestimation** — systematically underestimating risk in areas where failures are invisible until severe
- **Compliance-only** — treating minimum regulatory requirements as sufficient assessment
- **Risk theater** — performing risk-based assessment processes without genuine risk analysis

## Composes Into
- **risk-assessment** — the specific assessment type that evaluates risk
- **due-diligence-framework** — due diligence applies risk-based assessment to major decisions
- **quality-management-system** — QMS uses risk-based assessment to allocate quality control resources
- **compliance-assessment** — regulatory compliance uses risk-based assessment frameworks

## uncode.it Analog
**guard** (proportional) — Risk-based assessment is a `guard` system where the size of the guard is proportional to the cost of failure: `guard(low_risk, lightweight_check) | guard(medium_risk, structured_review) | guard(high_risk, full_audit)`. Like a `guard`, risk-based assessment determines which path a process takes based on assessed risk level. The key insight is that `guard` depth should scale with the cost of a false negative: a `guard` that fails to catch a catastrophic risk is worse than no `guard` at all.
