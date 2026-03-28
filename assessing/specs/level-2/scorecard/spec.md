---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: reduce
---

# Scorecard — L2 Assessment Primitive

## Primitive
A weighted aggregation of criteria scores into a composite result.

## Role
A scorecard is the instrument that makes assessment comparable and communicable. It translates a profile of criterion scores into a summary representation — a composite score, a rating category, a recommendation — that decision-makers can act on. Scorecards are the primary tool for making multiple-criteria assessments manageable: instead of reasoning across 8 separate dimensions, the scorecard presents a weighted summary with supporting detail. The scorecard's value is transparency: it shows which criteria were assessed, what each was scored, how they were weighted, and what the overall result was. This chain of reasoning is what makes the scorecard auditable and the assessment challengeable.

## Properties
- **Multi-criteria** — scorecards aggregate scores across multiple criteria
- **Weighted** — criteria are explicitly weighted to reflect relative importance
- **Summary-plus-detail** — scorecards show both the composite result and the underlying criterion scores
- **Decision-oriented** — scorecards are designed to support a specific decision
- **Auditable** — the full reasoning chain from criterion to composite is visible

## Behavior
```
Given: a set of criterion scores and defined weights
Apply: multiply each score by its weight and sum the products
Yield: a composite score, supporting criterion detail, and a decision recommendation
```

## Interactions
- **rubric** — rubric scores are the inputs to the scorecard
- **weight** — weighting is the defining structural feature of the scorecard
- **aggregate** — aggregation is the operation the scorecard executes
- **assessment-report** — the scorecard is typically embedded in the assessment report

## Failure Modes
- **Weight invisibility** — weights embedded in formula but not visible to decision-makers or assessed persons
- **Composite without context** — presenting only the composite score without criterion detail; hides the profile
- **Score inflation** — assessors aware of weights inflating scores on heavily-weighted criteria
- **False precision** — composite scores reported to decimal places beyond what the underlying reliability supports

## Composes Into
- **assessment-report** — scorecards are the summary structure of assessment reports
- **hiring-assessment** — interview scorecards aggregate candidate evaluations
- **performance-review** — performance scorecards capture multi-criterion evaluations
- **due-diligence-framework** — due diligence scorecards aggregate findings across domains

## uncode.it Analog
**reduce** — A scorecard is `reduce` with structure: it `reduce`s a list of `(criterion, score, weight)` tuples into a single composite using `weighted_sum`. The difference from a raw `reduce` is that the scorecard keeps the intermediate values visible — the `accumulator` at each step is part of the output, not just the final result. A scorecard that hides the intermediate values is a `reduce` that discards the fold history; it produces a number but not an explanation.
