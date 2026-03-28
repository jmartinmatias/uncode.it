---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: identity
---

# Validate — L1 Assessment Primitive

## Primitive
Verify that the assessment is measuring what it claims to measure.

## Role
Validate is the meta-operation that checks the assessment instrument, not the person being assessed. Where challenge tests a specific judgment, validate tests the assessment process itself: are the criteria the right criteria? Does the measurement instrument actually capture the construct? Do scores predict the outcomes they claim to predict? Validation is ongoing, not a one-time approval. An assessment validated in one context must be re-validated when context changes significantly. Validation requires both theoretical argument (why should this criterion predict this outcome?) and empirical evidence (does it, in practice?). The validation operation is what separates principled assessment from systematic pretense.

## Properties
- **Process-level** — validation targets the assessment process and instrument, not individual judgments
- **Theory-and-evidence** — valid validation requires both conceptual argument and empirical verification
- **Use-specific** — an assessment may be valid for one purpose and invalid for another
- **Ongoing** — validation is not permanent; it requires periodic re-examination
- **Consequential** — Messick's framework requires validation to include evidence about consequences, not just scores

## Behavior
```
Given: an assessment process, its claimed interpretations, and its intended decisions
Apply: gather theoretical and empirical evidence that the instrument measures what it claims to measure and produces the outcomes intended
Yield: a validity argument that specifies the degree to which the interpretation is warranted, with documented evidence
```

## Interactions
- **validity** — validate is the operation that establishes validity
- **challenge** — validate is systematic challenge applied to the instrument
- **criterion** — validation includes checking whether criteria capture what actually predicts outcomes
- **predictive validity** — the most practically significant validation test

## Failure Modes
- **Face validity acceptance** — accepting "looks valid" as sufficient
- **Historical validation** — treating prior use as evidence of validity
- **Validation by convenience** — validating only what is easy to validate
- **Validity generalization without evidence** — assuming validity transfers across contexts

## Composes Into
- **validity** — validation is the process that establishes validity
- **psychometrics** — the discipline that formalizes and quantifies validity
- **evidence-based-practice** — the philosophy that requires validation evidence for all assessment claims
- **accreditation** — external validation of an organization's assessment processes

## uncode.it Analog
**identity** — Validate is the `identity` check on the assessment instrument: does `assess(x)` actually return a representation of `x` on the construct claimed, or has some transformation occurred? Like `identity`, which confirms that `f(x) === x` — that a supposed no-op hasn't changed the value — validate confirms that `measure(construct) → score_of_construct` rather than `measure(construct) → score_of_something_else`. When validation fails, the assessment appears to measure one thing while actually measuring another: an identity violation.
