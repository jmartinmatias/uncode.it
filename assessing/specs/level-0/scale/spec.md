---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: type
---

# Scale — L0 Assessment Primitive

## Primitive
The range and granularity of possible scores or ratings; binary, ordinal, interval, or ratio.

## Role
Scale is the type system of assessment. Every measurement must be expressed on a scale, and the choice of scale determines what operations are mathematically valid. A binary scale (pass/fail) supports only classification. An ordinal scale (poor/fair/good/excellent) supports ranking but not arithmetic. An interval scale supports addition and subtraction but not ratios. A ratio scale (with a true zero) supports all arithmetic operations. Most assessment errors involving scale are violations of type safety: treating ordinal ratings as if they have interval properties and computing means of Likert scales as if the difference between "disagree" and "neutral" equals the difference between "neutral" and "agree."

## Properties
- **Four types** — nominal (categories without order), ordinal (order without equal intervals), interval (equal intervals, no true zero), ratio (equal intervals, true zero)
- **Type-constrains-operations** — the scale level determines which statistical operations are valid; violating this is measurement error
- **Granularity** — more granular scales offer more precision but require more assessor discrimination; coarser scales lose information but are more reliable
- **Communication** — scale design affects how results are understood by stakeholders; a 100-point scale feels more precise than a 5-point scale, but the extra precision may be illusory
- **Directional** — scales must specify which direction is better; this is not always obvious

## Behavior
```
Given: a property to be measured and a measurement purpose
Apply: define the range, granularity, and ordering of possible values
Yield: a defined value space that constrains and communicates measurement results
```

## Interactions
- **measurement** — scale defines the output type of measurement
- **rating** — a rating is a value on a scale
- **rubric** — rubric levels are scale points defined by behavioral anchors
- **reliability** — scale granularity affects achievable reliability; very fine scales often have lower inter-rater reliability
- **aggregate** — aggregation operations must respect scale type; averaging ordinal scales is a type error

## Failure Modes
- **Scale type violation** — computing means or standard deviations of ordinal data
- **Granularity mismatch** — scale has more distinctions than assessors can reliably make; inflated apparent precision
- **Scale compression** — assessors using only the middle of the scale; reduces effective scale range
- **Directionality ambiguity** — higher is better on most scales, but not all; left unstated, this produces errors
- **Context-free scale** — using the same scale across very different domains without checking equivalence

## Composes Into
- **rubric** — rubric levels are an operationalized ordinal scale
- **rating** — a rating is a scale value
- **psychometrics** — the discipline of designing and validating scales
- **classical-test-theory** — the framework for understanding scale-level measurement properties

## uncode.it Analog
**type** — Scale is the `type` system for assessment values. Just as a type determines which operations are valid on a value — you cannot add strings in a type-safe language — a scale determines which operations are valid on assessment scores. Treating ordinal scores as if they were interval is a type error: the computation runs, but the result is meaningless. Scale design is type system design: choosing the right `type` for measurement values constrains operations to those that are actually valid, preventing silent correctness failures.
