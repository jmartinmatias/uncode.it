---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: ratio
---

# Weight — L1 Assessment Primitive

## Primitive
Assign relative importance to different criteria.

## Role
Weight operationalizes the judgment that not all criteria matter equally. When a hiring assessment includes "technical skill" and "cultural fit" as criteria, weighting is the explicit declaration of which matters more and by how much. Weighting makes implicit importance explicit and auditable. Unweighted assessments implicitly treat all criteria as equal — which is itself a weighting decision, and often the wrong one. Good weighting is derived from analysis of what actually predicts success, not from intuition or political compromise. Research (especially Schmidt and Hunter's meta-analyses on personnel selection) shows that weighting matters less than criterion validity, but explicit weighting still improves transparency and defensibility.

## Properties
- **Explicit** — weights should be defined and published before assessment; implicit weighting is neither auditable nor defensible
- **Sum-constrained** — weights across criteria must sum to a meaningful total (usually 100%)
- **Derived** — best weights come from empirical analysis of what predicts outcomes, not from assumption
- **Stable** — weights must be fixed before assessment begins; adjusting weights after scores are available is outcome-manipulation

## Behavior
```
Given: a set of criteria with scores
Apply: assign a proportional importance factor to each criterion
Yield: a weighting scheme that determines each criterion's contribution to the composite score
```

## Interactions
- **criterion** — weights are assigned to criteria; the weight is a property of the criterion
- **aggregate** — weighting determines how scores combine in aggregation
- **scorecard** — a scorecard is an explicit record of criteria, weights, and scores
- **competency-framework** — frameworks often specify which competencies carry more weight for which roles

## Failure Modes
- **Equal-weight default** — treating all criteria as equally important by default; rarely true, often misleading
- **Post-hoc weighting** — adjusting weights after scores are known to achieve a desired outcome
- **Intuition-based weighting** — setting weights based on gut feel rather than analysis of what predicts performance
- **Weight proliferation** — so many criteria with small weights that no individual criterion can distinguish performance

## Composes Into
- **aggregate** — weighted scores are aggregated into a composite
- **scorecard** — explicit record of weights applied to criteria
- **rubric** — rubrics may implicitly encode weighting through which criteria are included

## uncode.it Analog
**ratio** — Weight is `ratio`: it defines the proportional contribution of each criterion to the whole. `weight(criterion_A) = 0.6` means criterion_A contributes 60% of the composite score — a `ratio` of the whole. Like a `ratio`, weighting is meaningful only when all components sum to the total: weights that don't add up to 100% produce a composite that is not a complete picture. And like any `ratio`, the validity of the result depends on the validity of the proportion chosen, not just the arithmetic.
