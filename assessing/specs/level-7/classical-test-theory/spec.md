---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: err
---

# Classical Test Theory — L7 Assessment Primitive

## Primitive
Observed score = true score + error; the foundational measurement model for assessment design and reliability analysis.

## Role
Classical Test Theory (CTT) is the foundational mathematical framework for assessment measurement. Its central model — observed score = true score + measurement error — is deceptively simple and profoundly useful. It formalizes what every assessor knows: any score contains noise. The question is how much. CTT provides methods for estimating how much of observed score variance reflects genuine differences in the attribute being measured (true score) versus random variation in the measurement process (error). Reliability coefficients, standard error of measurement, and item analysis all derive from CTT. While Item Response Theory (IRT) has superseded CTT for large-scale test development, CTT remains essential for practitioner-level assessment design — it provides the conceptual tools to understand and improve measurement quality.

## Properties
- **Error-modeling** — CTT makes measurement error explicit and quantifiable
- **Reliability-grounding** — reliability is the ratio of true score variance to observed score variance
- **Practical** — CTT is applicable with small samples; IRT requires large samples
- **Additive** — CTT assumes observed score is an additive combination of true score and error
- **Domain-general** — CTT applies to educational, psychological, and organizational assessment equally

## Behavior
```
Given: multiple measurements of the same construct (items on a test, repeated assessments, multiple raters)
Apply: analyze the consistency of measurements to estimate the proportion of variance attributable to true differences
Yield: a reliability coefficient and standard error of measurement quantifying measurement precision
```

## Interactions
- **reliability** — reliability coefficients are CTT-derived
- **measurement** — CTT models the error component of every measurement
- **psychometrics** — CTT is the foundational measurement model in psychometrics
- **scale** — CTT applies to interval-level scales

## Failure Modes
- **Error-free assumption** — designing assessment as if scores are perfectly accurate
- **Reliability-as-validity** — treating high reliability as evidence of validity
- **Sample-size blindness** — CTT reliability estimates are sample-dependent; small samples produce unstable estimates
- **Item-level blindness** — CTT gives test-level reliability without information about individual item quality

## Composes Into
- **psychometrics** — CTT is the foundational framework within psychometrics
- **reliability** — reliability theory is derived from CTT
- **calibration** — CTT provides the theoretical basis for understanding what calibration improves
- **humility-of-measurement** — CTT grounds the philosophical principle that all measurement contains error

## uncode.it Analog
**Err** (quantified) — CTT models every score as containing a systematic `Err` component: `score = true_score + Err(measurement)`. The `Err` is not a bug — it is an acknowledged property of all measurement. CTT's contribution is to make the `Err` quantifiable: reliability analysis estimates `Err` magnitude; standard error of measurement gives a range around each score. The implication is that every assessment score is a distribution, not a point: `score ± SEM` is the honest representation of what a test can tell you. Treating scores as exact is ignoring the `Err` component that CTT makes explicit.
