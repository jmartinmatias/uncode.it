---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: compare
---

# Criterion vs. Norm-Referenced — L4 Assessment Primitive

## Primitive
Criterion: did the person meet the standard? Norm: how does the person compare to the population?

## Role
The criterion vs. norm-referenced distinction defines what question the assessment is answering and therefore how results should be interpreted. Criterion-referenced assessment asks "did this person achieve the required standard?" — pass or fail, qualified or not, safe or unsafe. Norm-referenced assessment asks "where does this person fall in the distribution of comparable people?" — top 10%, average, below median. These are fundamentally different questions requiring different designs. A driving test is criterion-referenced: you either drive safely or you don't; it doesn't matter that you're better than average if you still fail the safety criteria. A college admissions process is often norm-referenced: the question is how you compare to the applicant pool, not whether you've met an absolute threshold. Confusing these patterns produces assessment systems that answer the wrong question.

## Properties
- **Purpose-determined** — the choice depends on what decision the assessment must support
- **Design-specifying** — criterion-referenced design requires standard-setting; norm-referenced requires norm development
- **Interpretation-changing** — the same score has different meaning under different frameworks
- **Often combined** — many practical assessments use both; the frameworks serve complementary purposes
- **Failure-mode different** — criterion-referenced fails by setting wrong standards; norm-referenced fails by using wrong reference populations

## Behavior
```
Given: an assessment purpose
Apply: criterion — compare performance against a defined standard
       norm-referenced — compare performance against a population distribution
Yield: criterion → pass/fail/level classification; norm → percentile rank or relative standing
```

## Interactions
- **standard** — criterion-referenced assessment requires a defined standard
- **norm** — norm-referenced assessment requires a population distribution
- **comparison** — the reference type is the key parameter in the compare operation
- **scale** — the two frameworks use scale differently; criterion-referenced uses ordinal-to-criterion mapping; norm-referenced uses population percentile

## Failure Modes
- **Criterion/norm confusion** — applying below-median norms as if they represent failing the standard
- **Standard drift to norm** — initially criterion-referenced systems gradually become norm-referenced as "about 20% fail" becomes an implicit target
- **Norm population mismatch** — norm-referencing against a non-equivalent population
- **Criterion without standard-setting** — calling a system criterion-referenced without rigorous standard-setting; produces arbitrary cutoffs

## Composes Into
- **rubric** — rubrics are inherently criterion-referenced
- **psychometrics** — psychometric instruments often support both frameworks
- **hiring-assessment** — selection often uses norm-referenced frameworks
- **certification-system** — certification is inherently criterion-referenced

## uncode.it Analog
**compare** (reference-typed) — This pattern is the explicit typing of the `reference` parameter in `compare(observed, reference)`. Criterion-referenced: `compare(observed, Criterion(defined_standard))` → `{Meets | Below | Exceeds}`. Norm-referenced: `compare(observed, Norm(population_distribution))` → `percentile_rank`. The computational insight is that these are not just different thresholds — they are different `reference` types with different semantics. Mixing them without awareness is a type error: the comparison runs, but the interpretation is wrong.
