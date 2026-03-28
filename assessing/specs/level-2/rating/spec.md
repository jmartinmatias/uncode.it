---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: map
---

# Rating — L2 Assessment Primitive

## Primitive
A categorical or numeric assignment on a defined scale.

## Role
A rating is the unit of expressed assessment. When an assessor commits to "3 out of 5" or "meets expectations" or "exceeds standard," they are issuing a rating. The rating is the concrete output of the scoring operation — it is where judgment meets record. Ratings enable comparison, aggregation, and tracking over time. They are also where accountability is most concentrated: a rating is a commitment, and it should be derivable from evidence and criteria. Rating systems are the most visible expression of an organization's assessment culture: whether ratings are taken seriously, whether assessors are trained and calibrated, whether ratings have meaningful consequences, and whether different groups receive systematically different ratings all reveal assessment health.

## Properties
- **Scale-bound** — ratings exist on a defined scale with a defined set of possible values
- **Criterion-anchored** — each rating level should be defined by observable behavioral anchors
- **Committing** — issuing a rating is a commitment to a specific evaluation; it should require evidence
- **Comparable** — ratings from calibrated assessors are comparable across subjects
- **Consequential** — ratings typically drive decisions; this is what makes their quality matter

## Behavior
```
Given: evidence about performance and a defined rating scale
Apply: assign the scale value that best matches the evidence given the defined level anchors
Yield: a rating on the defined scale with a specific evidence basis
```

## Interactions
- **scale** — ratings exist on a scale
- **score** — scoring is the operation that produces a rating
- **rubric** — rubrics define the behavioral anchors that give ratings meaning
- **calibration** — calibration ensures different assessors assign equivalent ratings for equivalent evidence

## Failure Modes
- **Detached rating** — assigning a rating without examining evidence
- **Recency effect** — rating based on most recent performance rather than the full assessment period
- **Social pressure rating** — adjusting ratings based on expected reaction rather than evidence
- **Forced distribution distortion** — ratings constrained by distribution quotas that override evidence

## Composes Into
- **scorecard** — ratings from multiple criteria aggregate into a scorecard
- **performance-review** — the primary output of a performance review is a set of ratings
- **360-feedback** — multi-rater feedback consists of ratings from multiple sources
- **norm** — norms are the distribution of ratings across a population

## uncode.it Analog
**map** output value — A rating is the value produced by `map(evidence, scale_fn)`: the `scale_fn` translates evidence characteristics into a position on the scale. The rating is the single value that the map operation returns — it compresses a rich body of evidence into one communicable number or category. Like any `map` output, the rating's validity depends entirely on the quality of the mapping function (`scale_fn`), which is defined by the rubric anchors and enforced by calibration.
