---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: constant
---

# Standard — L0 Assessment Primitive

## Primitive
The defined level of performance or quality that constitutes acceptable or excellent.

## Role
A standard answers the question: how good is good enough? Without a standard, a criterion tells you what to look at but not what to look for. Standards make assessment criterion-referenced rather than impressionistic — they anchor what "meets expectations" means so that different assessors, at different times, in different contexts, are evaluating against the same reference. The standard is the invariant element in a valid assessment: it does not shift based on who is being assessed, what mood the assessor is in, or what the competitive field looks like.

## Properties
- **Absolute** — a standard is a defined level, not a relative position in a distribution; it does not change based on who else is being assessed
- **Accessible** — the standard must be communicated to the assessed before assessment; hidden standards are unfair by definition
- **Graduated** — effective standards specify multiple levels (below standard, meets standard, exceeds standard), not just pass/fail
- **Grounded** — standards should be set based on what success actually requires, not on historical averages or what is easy to achieve
- **Revisable** — standards may be updated as conditions change, but only through explicit deliberate process, not implicitly during assessment

## Behavior
```
Given: a criterion (what is being assessed) and evidence (what was observed)
Apply: compare the evidence against the defined level of performance
Yield: a classification — below standard, meets standard, exceeds standard — with a rationale
```

## Interactions
- **criterion** — a criterion specifies what is assessed; a standard specifies the required level
- **benchmark** — a benchmark is an empirically derived standard, often based on top performers
- **norm** — a norm is a population average; a standard is a required level; these are often confused but are fundamentally different
- **rubric** — rubrics operationalize standards into observable behavioral descriptions at each level
- **calibration** — keeping assessors aligned to the same standard over time

## Failure Modes
- **Standard inflation** — raising the stated standard without raising the actual requirement; assessment loses meaning
- **Standard compression** — treating nearly all performance as meeting the standard; reduces discrimination between levels
- **Moving standard** — the standard shifts based on who is being assessed; violates fairness
- **Implicit standard** — the assessor has a standard in mind but has not made it explicit; leads to inconsistency and challenge
- **Aspirational vs. operational confusion** — stating an aspirational standard but operationally applying a lower one

## Composes Into
- **rubric** — standards operationalized into behavioral descriptions across performance levels
- **benchmark** — empirically derived standard from top performers
- **certification-system** — systems that assess against defined standards and issue credentials
- **compliance-assessment** — standards set by regulation or policy

## uncode.it Analog
**constant** — A standard is a `constant` in the assessment program: it is defined once, held invariant throughout the evaluation, and provides the reference point against which all comparisons are made. Just as a `constant` cannot change value at runtime without breaking the program's guarantees, a standard cannot change mid-assessment without invalidating the result. The `compare` operation always compares against this constant — this is what makes comparison meaningful rather than arbitrary.
