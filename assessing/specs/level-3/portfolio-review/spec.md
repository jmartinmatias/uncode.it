---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: reduce
---

# Portfolio Review — L3 Assessment Primitive

## Primitive
Systematic evaluation of a curated collection of work across time; reveals development trajectory.

## Role
Portfolio review is the assessment technique that corresponds to the portfolio-of-evidence structure. It is the systematic process of evaluating accumulated work evidence — not a single output but a body of work, reviewed against defined criteria, with attention to both the quality of individual pieces and the trajectory over time. Portfolio review is especially powerful in developmental contexts: a candidate who shows consistent improvement over six months reveals something about their learning orientation that no single performance assessment can capture. It is also the dominant assessment form in creative and knowledge work, where the work itself is the best evidence of capability.

## Properties
- **Longitudinal** — reviews assess work over time, not just a single instance
- **Criterion-anchored** — effective portfolio review applies defined criteria systematically, not just impressionistic overall judgment
- **Trajectory-sensitive** — reviewers should note the direction of change, not just the current level
- **Evidence-based** — specific work examples support each rating
- **Selective** — reviewers must address both strongest and weakest examples

## Behavior
```
Given: a portfolio of evidence and defined assessment criteria
Apply: evaluate each criterion against the full body of evidence; note trajectory and patterns
Yield: a criterion-by-criterion assessment that addresses both current level and developmental direction
```

## Interactions
- **portfolio-of-evidence** — portfolio review is the assessment process for the portfolio structure
- **rubric** — rubrics guide systematic criterion-by-criterion evaluation
- **feedback** — portfolio review generates specific, evidence-grounded feedback
- **developmental** — portfolio review is inherently developmental; it reveals growth, not just position

## Failure Modes
- **Impression-only review** — overall impression without criterion-by-criterion evidence
- **Best-work bias** — evaluating only the strongest examples; misses the consistent level
- **Worst-work bias** — allowing weakest examples to dominate the overall judgment
- **Trajectory-blind** — evaluating the portfolio as a set of snapshots rather than a developmental arc

## Composes Into
- **portfolio-of-evidence** — portfolio review is the assessment event that makes portfolios useful
- **learning-assessment** — portfolio-based learning assessment
- **hiring-assessment** — work portfolios in creative and technical hiring
- **evidence-portfolio** — the evolution toward portfolio-based assessment

## uncode.it Analog
**reduce** (over temporal evidence set) — Portfolio review is `reduce(portfolio, criterion_evaluation_fn)` where the collection is ordered by time and the accumulator tracks both level and trajectory. Unlike assessing a single work product, portfolio review `reduce`s across the full time-ordered set, building an understanding of where the person is *and* which direction they are moving. The trajectory information emerges only from the `reduce` over the sequence; no single element reveals it.
