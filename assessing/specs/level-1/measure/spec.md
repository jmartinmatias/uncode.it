---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Measure — L1 Assessment Primitive

## Primitive
Assign a value to an observed property using a defined instrument or scale.

## Role
Measure translates observation into a value on a defined scale. It is where the qualitative becomes the quantitative — or at least the categorical. Measurement requires an instrument (rubric, psychometric test, timing device, count of behaviors) and a scale (what values are possible). The instrument determines how the measurement is made; the scale determines what the output means. Measurement is the most technical operation in assessment: it is where psychometric properties — reliability, validity, error — are most directly managed. Poor measurement invalidates everything built on top of it.

## Properties
- **Instrument-mediated** — measurement always uses a tool; the tool introduces its own properties that must be understood
- **Scale-expressing** — measurement output exists on a scale; the scale type determines valid operations on the output
- **Error-containing** — all measurement contains error; the question is how much
- **Repeatable** — a valid measurement can be repeated and should produce consistent results within known error bounds

## Behavior
```
Given: an observation and a defined measurement instrument
Apply: apply the instrument to assign a value to the observed property
Yield: a score or category on the defined scale, with associated measurement error
```

## Interactions
- **scale** — defines the output type; measurement produces a value on a scale
- **reliability** — the consistency of measurement; reliability analysis quantifies measurement error
- **calibrate** — calibration ensures different assessors apply the instrument consistently
- **score** — scoring translates the measurement output into a summarizing rating

## Failure Modes
- **Instrument-construct mismatch** — applying an instrument that doesn't capture the intended property
- **Scale violation** — measuring in ordinal units and treating them as interval
- **Uncalibrated instrument** — using a measurement tool that has not been validated for the specific context

## Composes Into
- **score** — measurement produces the input for scoring
- **psychometrics** — the science of designing and validating measurement instruments
- **classical-test-theory** — the theoretical framework for measurement error

## uncode.it Analog
**apply** — Measure is `apply`: apply the measurement function to the observed object. `apply(measure_instrument, observed_property)` → `value_on_scale`. The instrument is the function; the property is the argument; the scale value is the result. Like any `apply`, the properties of the output depend on the properties of the function applied — a poorly designed instrument produces poorly meaningful output regardless of how carefully it is applied.
