---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: list
---

# Portfolio of Evidence — L2 Assessment Primitive

## Primitive
A curated collection of work samples demonstrating capability over time.

## Role
A portfolio of evidence transcends the snapshot limitation of point-in-time assessment. Where a single interview or test captures performance at a specific moment, a portfolio captures performance across contexts, over time, and in a variety of conditions. This makes portfolios the highest-validity evidence structure for assessing developing capability: they show trajectory, not just position; depth, not just performance; and capability under varied conditions, not just in a controlled assessment setting. Portfolios are increasingly replacing traditional credential-and-interview assessments in creative, technical, and professional fields where the work itself is available to be evaluated.

## Properties
- **Curated** — not all evidence; selected evidence that makes the strongest case for the claim being supported
- **Longitudinal** — evidence across time; reveals development trajectory, not just current state
- **Multi-modal** — includes diverse evidence types: work products, feedback, self-reflection, peer assessment
- **Self-narrated** — the portfolio owner provides context and reflection; this is part of the evidence
- **Criterion-organized** — effective portfolios organize evidence by criterion, not just chronologically

## Behavior
```
Given: a claim about capability and a defined set of criteria
Apply: curate work samples and other evidence that demonstrate capability against each criterion
Yield: a structured collection of evidence supporting a specific capability claim
```

## Interactions
- **evidence** — a portfolio is a structured collection of evidence
- **work-sample** — work samples are the primary evidence type in portfolios
- **portfolio-review** — portfolio review is the assessment technique for evaluating portfolios
- **evidence-portfolio** — the L8 evolution pattern describing the shift toward portfolio-based assessment

## Failure Modes
- **Cherry-picking without reflection** — selecting only best work without acknowledging limitations
- **Volume over quality** — including all evidence rather than the most relevant
- **Criterion-less portfolio** — evidence without clear connection to evaluation criteria
- **Portfolio as resume** — listing what was done rather than demonstrating what was learned

## Composes Into
- **portfolio-review** — the technique for systematically evaluating a portfolio
- **evidence-portfolio** — the evolution pattern where portfolios replace snapshot assessments
- **learning-assessment** — portfolios are the richest learning assessment structure
- **hiring-assessment** — work portfolios are increasingly used in hiring for creative and technical roles

## uncode.it Analog
**list** (of `result` observations) — A portfolio is a `list` of `result` observations, each representing a performance instance: `[result(criterion, evidence, context, date), ...]`. Unlike a single `result`, a portfolio enables analysis of the distribution — are results consistently strong? improving over time? context-dependent? The portfolio is the data structure that transforms point-in-time assessment into longitudinal assessment: you can run statistics over it, look for patterns, and make much stronger capability inferences than any single `result` supports.
