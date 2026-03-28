---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: memoize
---

# Reliability — L0 Assessment Primitive

## Primitive
The consistency of an assessment across different assessors, times, or contexts.

## Role
Reliability is the statistical property that makes assessment trustworthy. A reliable assessment produces the same result when applied to the same person, work, or situation under the same conditions. Without reliability, assessment is noise: you cannot compare two people's scores because you cannot know whether the difference reflects genuine difference in performance or random variation in the assessment. Classical test theory formalizes this as observed score = true score + error; reliability is the ratio of true score variance to observed score variance. High reliability means most of the variation in scores reflects genuine differences; low reliability means scores are dominated by measurement error.

## Properties
- **Types** — inter-rater (across assessors), test-retest (across time), internal consistency (across items), parallel-forms (across equivalent instruments)
- **Quantifiable** — reliability is expressed as a correlation coefficient; α > 0.80 is commonly acceptable; α > 0.90 for high-stakes decisions
- **Necessary not sufficient** — a perfectly reliable assessment can still be invalid; reliability is a floor, not a ceiling
- **Improvable** — reliability can be increased through clearer criteria, training, calibration, and structured instruments
- **Context-sensitive** — reliability appropriate for a low-stakes formative assessment may be insufficient for a high-stakes credentialing decision

## Behavior
```
Given: multiple assessments of the same object under equivalent conditions (different raters, times, or item sets)
Apply: calculate the correlation between the assessments
Yield: a reliability coefficient indicating the proportion of score variance attributable to true differences
```

## Interactions
- **validity** — reliability is necessary but not sufficient for validity; reliability limits the maximum possible validity
- **calibration** — the primary mechanism for increasing inter-rater reliability
- **bias** — systematic bias reduces reliability by introducing non-random error
- **standard-error-of-measurement** — the practical expression of reliability: the expected range of score variation for a given individual
- **classical-test-theory** — the framework that formalizes reliability as true score + error

## Failure Modes
- **False precision** — reporting scores to decimal places beyond what reliability supports
- **Reliability-validity confusion** — treating high Cronbach's alpha as evidence of validity
- **Context reliability blindness** — establishing reliability in one context and assuming it transfers
- **Rater drift** — inter-rater reliability degrades over time without recalibration
- **Reliability for one group** — instrument reliability established in one population without checking equivalence in target populations

## Composes Into
- **calibration** — the process that improves inter-rater reliability
- **classical-test-theory** — the theoretical framework for reliability analysis
- **psychometrics** — the discipline that quantifies and optimizes reliability
- **behavioral-anchored-rating-scale** — the technique most directly designed to improve inter-rater reliability

## uncode.it Analog
**memoize** — Reliability is the assessment equivalent of `memoize`: the same input should produce the same output. A reliable assessment is one where the `assess(subject)` function returns a consistent value regardless of when it is called, which rater calls it, or what the ambient conditions are. When reliability is low, the function is effectively randomized — identical subjects get different scores not because of real differences but because the function itself is noisy. `memoize` makes determinism explicit; reliability measurement makes consistency empirically evaluable.
