---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: compare
---

# Comparison — L0 Assessment Primitive

## Primitive
Evaluating something against a reference point: standard, norm, baseline, or peer.

## Role
Comparison is the operation that gives measurement its meaning. A score of 72 means nothing without a reference: is 72 out of 100? Against a norm where 85 is average? Against a passing standard of 70? Against last year's baseline of 65? The reference point determines what the number means. Comparison is the primitive that connects measurement to judgment. It is also where the criterion-vs-norm distinction lives: comparing against a standard asks "does this meet the requirement?"; comparing against a norm asks "how does this rank in the population?" These are different questions and often require different decisions.

## Properties
- **Reference-dependent** — every comparison requires an explicit reference point; implicit references produce confusion
- **Direction-specified** — comparison must specify whether higher or lower is better; this is not always obvious
- **Type-declared** — the reference type (standard, norm, baseline, benchmark, peer) must be explicit
- **Single-axis** — a comparison operates on one dimension at a time; multi-dimensional comparison requires decomposition
- **Relative** — comparison does not produce an absolute quality claim, only a relational one

## Behavior
```
Given: a measured value and a reference point (standard, norm, baseline, or peer)
Apply: evaluate whether the measured value is above, below, or at the reference
Yield: a relational result — exceeds, meets, falls below — with the reference point specified
```

## Interactions
- **measurement** — measurement provides the values; comparison gives them meaning
- **standard** — criterion-referenced comparison asks if the measurement meets the standard
- **norm** — norm-referenced comparison asks where the measurement falls in the population
- **benchmark** — comparison against an empirically derived best-practice reference
- **baseline** — comparison against the assessed entity's own prior state

## Failure Modes
- **Reference ambiguity** — comparing against an unspecified or shifting reference
- **Criterion/norm confusion** — using norm-referenced interpretation when the question requires criterion-referenced judgment (e.g., declaring all below-median hires unqualified when most meet the standard)
- **Inappropriate peer comparison** — comparing against a non-equivalent reference population
- **Missing baseline** — claiming improvement without a documented starting point

## Composes Into
- **scoring** — translating a comparison into a categorical or numeric rating
- **criterion-vs-norm-referenced** — the L4 pattern that makes the choice of reference explicit
- **benchmark** — the reference point for aspirational comparison
- **norm** — the reference distribution for relative comparison

## uncode.it Analog
**compare** — Comparison directly instantiates the `compare` primitive: given two values and a defined ordering, return a relational result. The assessment insight is that the reference point is as important as the thing being measured — choosing a norm vs. a standard changes what the comparison means, even when the measured value is identical. This is why `compare` in assessment has a required parameter that pure computational `compare` often leaves implicit: `compare(observed, reference_type, reference_value)`.
