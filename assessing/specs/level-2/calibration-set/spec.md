---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: memoize
---

# Calibration Set — L2 Assessment Primitive

## Primitive
Exemplar performances anchoring each level of a rubric; used to align assessors.

## Role
A calibration set is the library of concrete examples that make abstract rubric levels interpretable. Where a rubric describes what each level looks like in words, a calibration set shows it. The calibration set is the translation layer between the rubric's text and assessors' application of it. It contains anchor examples — typically a range of performances at each level — along with expert annotations explaining why each example was rated as it was. Without a calibration set, rubric application is highly variable: different assessors read the same descriptors and develop different mental models of what they mean. With a calibration set, assessors develop shared interpretations grounded in concrete performance.

## Properties
- **Level-anchored** — calibration sets contain examples at each rubric level, not just at the extremes
- **Annotated** — examples include explanations of why they receive the rating they do
- **Maintained** — calibration sets require curation as field standards evolve
- **Curated** — not all examples; specifically selected ones that are unambiguous representatives of each level
- **Accessible** — calibration sets must be accessible to all assessors, not just training coordinators

## Behavior
```
Given: a rubric with defined performance levels
Apply: identify or create example performances at each level; annotate them with scoring rationale
Yield: a library of concrete anchors that assessors can reference to align their interpretation of rubric levels
```

## Interactions
- **rubric** — calibration sets make rubric levels concrete
- **calibrate** — calibration sessions use calibration sets as their primary tool
- **reliability** — calibration sets improve inter-rater reliability
- **benchmark** — top-level calibration examples often represent benchmark performance

## Failure Modes
- **Stale exemplars** — calibration sets not updated as field standards change
- **Level gaps** — calibration set has anchors at extreme levels but not in the middle; middle levels remain ambiguous
- **Annotation-free examples** — examples without rationale annotation; assessors cannot learn from them
- **Restricted access** — calibration sets available only in training, not available as ongoing reference

## Composes Into
- **calibrate** — calibration sessions are organized around calibration sets
- **behavioral-anchored-rating-scale** — BARS is effectively a rubric with calibration set built in
- **performance-management-system** — organizational PM systems require maintained calibration sets
- **certification-system** — calibration sets anchor standard-setting in credentialing systems

## uncode.it Analog
**memoize** (of canonical examples) — A calibration set is a `memoize` cache of canonical assessment outputs: `memoize_cache[criterion][level] = exemplar_with_annotation`. When an assessor encounters a performance, they `lookup(criterion, performance_characteristics)` to find the closest exemplar, use it to anchor their rating, and proceed. Like `memoize`, the calibration set trades storage for consistency: by caching canonical examples, it prevents different assessors from computing different outputs for equivalent inputs. The cache must be invalidated and refreshed when the rubric or standards change.
