---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: map
---

# Peer Review — L3 Assessment Primitive

## Primitive
Assessment by equals with relevant expertise; used in academic, professional, and organizational contexts.

## Role
Peer review is the foundational quality mechanism of knowledge work. In academic publishing, in professional licensing, in organizational performance, the judgment of qualified peers is often the most relevant and most credible assessment available. Peers have privileged access to the quality of the work: a statistician reviewing a statistical analysis knows what good work looks like in a way that a manager cannot. Peer review distributes evaluative authority to those with domain expertise, reducing single-point judgment failure. In organizational contexts, peer review is one of the most valuable sources of assessment data — people who work alongside someone see performance dimensions that managers and direct reports simply cannot observe.

## Properties
- **Expertise-grounded** — peers should have genuine domain competence to assess the work
- **Structured** — unstructured peer feedback is often either conflict-averse or idiosyncratic; structure improves consistency
- **Anonymized in high-stakes contexts** — anonymity reduces social pressure effects on peer ratings
- **Criterion-anchored** — effective peer review provides specific evidence against defined criteria
- **Complementary** — peer review is most valuable in combination with other perspectives, not as sole arbiter

## Behavior
```
Given: a work product, performance record, or capability claim and a set of qualified peers
Apply: structured evaluation of work against defined criteria by domain-competent peers
Yield: criterion-anchored assessments from multiple perspectives with domain expertise
```

## Interactions
- **360-feedback** — peer review is one source category in 360-degree feedback
- **calibration** — peer reviewers require calibration to apply criteria consistently
- **bias** — peer review introduces social desirability bias; anonymization and structure mitigate it
- **multi-rater** — peer review is one implementation of the multi-rater pattern

## Failure Modes
- **Collegial avoidance** — peers systematically avoid negative ratings to protect relationships
- **Competitiveness distortion** — peers in competitive environments rate rivals lower
- **Expertise mismatch** — peers reviewing work outside their domain competence
- **Gaming** — coordinated peer rating strategies among connected groups

## Composes Into
- **360-feedback** — peer perspective is one of four in 360
- **multi-rater** — peer review is one implementation of multi-rater assessment
- **organizational-health** — aggregate peer review data reveals organizational culture
- **quality-management-system** — peer review is a core QMS quality mechanism

## uncode.it Analog
**map** (over qualified reviewers) — Peer review is `map(peers_with_expertise, evaluate_fn)` → `[peer_assessments]`. The domain-expertise requirement is the filter on who qualifies as a valid input to the map: `filter(peers, has_domain_expertise)` before applying the evaluation function. Unlike manager assessment (one function applied once) or self-assessment (the function applied to itself), peer review generates a distribution of assessments from multiple qualified observers — enabling both aggregate judgment and disagreement analysis.
