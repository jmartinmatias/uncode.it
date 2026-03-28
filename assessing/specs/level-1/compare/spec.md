---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: compare
---

# Compare — L1 Assessment Primitive

## Primitive
Evaluate the measured value against a standard, norm, or other reference.

## Role
Compare is where measurement becomes evaluation. A score has no evaluative meaning until it is placed in relation to a reference point. The compare operation takes the output of measure and the definition of a standard (or norm, or baseline) and produces a relational result: above, below, or at the reference. The compare operation is where the criterion vs. norm-referenced distinction becomes concrete: comparing against a criterion asks "does this meet the requirement?"; comparing against a norm asks "where does this fall in the distribution?" Both are valid operations; they answer different questions and should not be conflated.

## Properties
- **Reference-required** — compare always requires a reference point; comparison without reference is not comparison
- **Type-sensitive** — the reference type (criterion, norm, baseline, benchmark) changes the meaning of the result
- **Bidirectional** — comparison establishes whether the measured value exceeds, meets, or falls below the reference
- **Decision-relevant** — compare is often the final operation before judgment; it most directly enables the decision

## Behavior
```
Given: a measured value and a defined reference point
Apply: evaluate whether the measured value exceeds, meets, or falls below the reference
Yield: a relational classification with the reference explicitly named
```

## Interactions
- **measurement** — measurement provides the value; compare gives it meaning
- **standard** — the most common reference in criterion-referenced assessment
- **norm** — the reference in norm-referenced assessment
- **score** — compare produces the input to scoring
- **criterion-vs-norm-referenced** — the L4 pattern that makes the reference-type choice explicit

## Failure Modes
- **Implicit reference** — comparison made against an unstated reference that different assessors interpret differently
- **Reference switching** — shifting between criterion and norm references within a single assessment without acknowledging the switch
- **Reference population error** — norm-referencing against a non-equivalent population

## Composes Into
- **score** — the output of comparison becomes a score
- **judgment** — comparison is the most direct input to judgment
- **criterion-vs-norm-referenced** — the pattern that formalizes the comparison-reference choice

## uncode.it Analog
**compare** — Compare is the direct instantiation of the `compare` primitive. In assessment, `compare(measured_value, reference)` returns a three-way relational result: `Greater | Equal | Less`. The assessment-specific insight is that the `reference` parameter is typed: `Criterion | Norm | Baseline | Benchmark | Peer` — and the same `measured_value` produces different interpretations depending on which reference type is used. This is why reference-type must be a first-class parameter, not an implicit assumption.
