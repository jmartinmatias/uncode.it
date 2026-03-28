---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: compare
---

# Norm — L2 Assessment Primitive

## Primitive
The distribution of scores in a reference population; enables relative positioning.

## Role
A norm is the statistical description of how a population performs on an assessment — the mean, standard deviation, and distribution of scores. Norms enable norm-referenced interpretation: instead of asking "did this score meet the standard?" the norm-referenced question is "where does this score fall in the distribution of scores for comparable people?" Norms are essential in psychometric testing: a score of 72 on a cognitive ability test means nothing without a norm; knowing that 72 is at the 85th percentile for the reference population is what makes the score interpretable. Norms are powerful but require careful management of the reference population: norms based on a non-representative population mislead rather than inform.

## Properties
- **Population-defined** — a norm is always a norm for a specific population; norms from different populations are not interchangeable
- **Descriptive not prescriptive** — norms describe what is, not what should be; they do not constitute standards
- **Stable** — norms should be based on large, representative samples and updated periodically
- **Normative vs. criterion confusion risk** — the most common misuse is treating population average as acceptable standard

## Behavior
```
Given: scores from a defined reference population on a specific assessment
Apply: calculate the distribution parameters (mean, SD, percentile ranks)
Yield: a norm table enabling interpretation of individual scores relative to the population
```

## Interactions
- **comparison** — norm comparison asks where an individual score falls in the population
- **criterion-vs-norm-referenced** — the design pattern that makes the norm/criterion distinction explicit
- **psychometrics** — norms are a fundamental psychometric concept
- **standard** — norms must be distinguished from standards; they answer different questions

## Failure Modes
- **Norm-as-standard confusion** — treating below-median performance as "failing" when the standard may be much lower
- **Norm population mismatch** — comparing against a norm from a different population
- **Outdated norms** — using norms established for a population that no longer represents the relevant comparison group
- **Small-sample norms** — norms derived from too few subjects to be stable

## Composes Into
- **criterion-vs-norm-referenced** — the pattern that formalizes how norms are used in assessment design
- **psychometrics** — the discipline that formalizes norm construction and interpretation
- **hiring-assessment** — cognitive tests and psychometrics use norms for interpretation
- **learning-assessment** — standardized tests use national norms for interpretation

## uncode.it Analog
**compare** baseline — A norm is the reference distribution against which `compare` operates in norm-referenced assessment. Where a standard is a single reference point, a norm is a full distribution: `compare(score, norm_distribution)` → `percentile_rank`. The norm converts an absolute score into a relational one: not "meets the requirement" but "ranks at the Nth percentile among comparable people." This makes the comparison more informative but more sensitive to the quality of the reference population.
