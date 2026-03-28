---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: apply
---

# Psychometric Testing — L3 Assessment Primitive

## Primitive
Standardized, normed instruments measuring cognitive ability, personality, or specific aptitudes.

## Role
Psychometric testing is the most scientifically grounded assessment technique. A psychometric test is a standardized instrument that has been developed according to the principles of psychometrics: items selected based on empirical response analysis, reliability quantified, validity established against relevant outcomes, and norms developed from representative populations. Cognitive ability tests (general mental ability, g) are the single highest predictor of job performance across most roles (validity around 0.51, Schmidt & Hunter, 1998). Personality tests (especially conscientiousness and emotional stability) add incremental validity. Unlike interviews, which are subject to candidate impression management, psychometric tests access stable individual characteristics that are harder to fake.

## Properties
- **Standardized** — all test-takers receive identical items under identical conditions
- **Normed** — scores are interpreted relative to a reference population
- **Validated** — instruments have established validity evidence for specific interpretations and uses
- **Reliable** — instruments have quantified reliability meeting minimum standards for the stakes level
- **Professionally administered** — high-stakes psychometric testing requires qualified administration and interpretation

## Behavior
```
Given: a defined construct to be measured (cognitive ability, personality factor, specific aptitude)
Apply: administer the standardized instrument under prescribed conditions; score using the defined algorithm
Yield: a normed score with known reliability and validity properties
```

## Interactions
- **reliability** — psychometrics quantifies reliability using Cronbach's alpha and test-retest coefficients
- **validity** — validity evidence is a defining property of a psychometric instrument
- **norm** — psychometric scores are interpreted using norms
- **classical-test-theory** — the theoretical framework underlying psychometric instrument design

## Failure Modes
- **Validity generalization error** — using an instrument validated for one purpose for a different one
- **Norm mismatch** — interpreting scores against an inappropriate norm population
- **Adverse impact neglect** — failing to assess whether the instrument has different predictive properties for different demographic groups
- **Sole-instrument reliance** — basing high-stakes decisions on a single psychometric instrument

## Composes Into
- **hiring-assessment** — cognitive and personality tests are common components of hiring batteries
- **psychometrics** — the theoretical and technical framework for psychometric test development
- **classical-test-theory** — the measurement theory underlying test design
- **capability-assessment** — psychometric testing is used in organizational capability assessment

## uncode.it Analog
**apply** (to a validated instrument) — Psychometric testing is `apply(validated_instrument, test_taker)` where the `validated_instrument` has known properties: reliability coefficient, validity coefficients for specific predictions, norm population. The value of psychometric testing over informal assessment is that the function's properties are known before it is applied — its error rate, its validity for specific predictions, its norm basis. Using an unvalidated assessment instrument is applying a function with unknown properties: you get an output, but you cannot know what it means.
