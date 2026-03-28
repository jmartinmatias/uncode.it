---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: identity
---

# Baseline — L2 Assessment Primitive

## Primitive
The documented starting point against which progress is measured.

## Role
A baseline is the pre-assessment measurement that makes growth visible. Without a baseline, there is no way to distinguish between someone who was excellent at the start and remained excellent (no development) and someone who started weak and became excellent (significant development). The baseline is also the integrity check on developmental claims: organizations that claim their assessments drive improvement must be able to show what people scored before the intervention. In research terms, the baseline is the pre-test; in assessment terms, it is the documented starting state. Baseline measurement is especially important in developmental assessment contexts (coaching, training, performance improvement) where the purpose is to detect and reinforce change.

## Properties
- **Pre-assessment** — baselines are established before any intervention begins
- **Documented** — baselines must be formally recorded; remembered starting points are unreliable
- **Criterion-aligned** — baselines are measured on the same criteria as subsequent assessments
- **Referenced** — subsequent assessments are explicitly compared against the baseline
- **Stable** — baselines should not be recalculated retroactively; they are anchors

## Behavior
```
Given: an entity about to undergo development or change
Apply: measure and document current state on all criteria to be subsequently assessed
Yield: a documented baseline that enables progress measurement and developmental claims
```

## Interactions
- **comparison** — baseline comparison asks "how much has this changed?"
- **measurement** — baseline is an initial measurement that all subsequent measurements are compared against
- **continuous-vs-periodic** — continuous assessment requires clear baselines for trend analysis
- **developmental** — developmental assessment requires baselines to demonstrate progress

## Failure Modes
- **Missing baseline** — claiming improvement without having established a starting point
- **Post-hoc baseline** — establishing "baseline" after the intervention has begun
- **Baseline drift** — adjusting the baseline documentation based on later outcomes
- **Criterion-mismatch baseline** — measuring the baseline on different criteria than subsequent assessments

## Composes Into
- **developmental** — baseline is required for developmental assessment to be meaningful
- **continuous-assessment** — continuous assessment is the ongoing measurement against baseline
- **performance-management-system** — PM systems establish annual baselines for tracking
- **capability-assessment** — organizational capability assessments require documented baselines

## uncode.it Analog
**identity** (pre-intervention state) — A baseline is `identity(entity)` captured before any transformation is applied: `baseline = observe(entity, t=0)`. Just as `identity` establishes what something is before any operations are applied — the pure, unmodified state — a baseline establishes what the assessed entity's state is before any intervention. Subsequent assessments ask: `compare(observe(entity, t=n), baseline)`. Without the baseline, you know the current state but not the trajectory: `identity` without a reference is just a value, not a change measurement.
