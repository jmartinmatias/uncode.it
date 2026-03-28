---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: reduce
---

# Aggregate — L1 Assessment Primitive

## Primitive
Combine multiple scores or judgments into a composite.

## Role
Aggregate is the operation that converts a profile of scores into a single result. Most assessment requires multiple criteria, and at some point those criteria must be combined into an overall judgment or decision. Aggregation is where weighting decisions become consequential and where compensatory vs. non-compensatory models diverge: a compensatory model allows a high score on one criterion to offset a low score on another; a non-compensatory model requires all criteria above a threshold, with no offsetting. The aggregation model embeds a theory about the structure of capability or quality, and that theory should be made explicit. Aggregation always involves loss of information; the question is whether the aggregated result preserves the distinctions that matter for the decision.

## Properties
- **Model-dependent** — aggregation requires a model (compensatory, non-compensatory, conjunctive, disjunctive); the model is itself a design decision
- **Information-compressive** — aggregation reduces a profile to a point; information is always lost
- **Weight-sensitive** — aggregated results are sensitive to weighting; small weight changes can change outcomes
- **Auditable** — the aggregation formula should be documented so outcomes can be explained and challenged

## Behavior
```
Given: a set of weighted criterion scores
Apply: apply the aggregation model (sum, product, minimum, conditional) to produce a composite
Yield: a single composite score or classification representing the overall assessment result
```

## Interactions
- **weight** — weighting determines the contribution of each score to the aggregate
- **score** — scores are the inputs to aggregation
- **scorecard** — the structure that records the aggregation formula and result
- **holistic-vs-analytical** — the L4 pattern that makes the aggregation approach choice explicit

## Failure Modes
- **Model mismatch** — using a compensatory model when the domain requires non-compensatory (e.g., minimum safety thresholds)
- **Averaging ordinal scores** — treating ordinal ratings as interval for summation
- **Aggregation before discrimination** — collapsing scores before examining the profile; misses patterns that only appear in disaggregated data
- **Weight-dominance blindness** — one heavily weighted criterion effectively makes all others irrelevant; the aggregation is a disguised single-criterion decision

## Composes Into
- **scorecard** — the structured artifact of aggregation
- **assessment-report** — the composite score is the summary finding of the report
- **hiring-assessment** — aggregation of interview and test scores into a hiring recommendation
- **holistic-vs-analytical** — the design choice about how aggregation occurs

## uncode.it Analog
**reduce** — Aggregate is `reduce`: fold a collection of criterion scores into a single value using a combining function. `reduce(scores, weighted_sum)` → `composite_score`. Like `reduce`, aggregation is sensitive to both the combining function and the initial accumulator. Change the combining function (from weighted sum to minimum) and you change the result even with identical inputs. The assessment insight is that the combining function encodes a theory of capability: is excellence on one dimension compensatory for weakness on another? `reduce` requires that theory to be explicit.
