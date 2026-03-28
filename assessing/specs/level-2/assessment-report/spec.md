---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: result
---

# Assessment Report — L2 Assessment Primitive

## Primitive
The documented outcome of an assessment with evidence, scores, and rationale.

## Role
The assessment report is the formal output of the assessment process. It is the artifact that converts an assessment event into an accountable record. A well-formed assessment report contains the evidence gathered, the criteria applied, the scores assigned with rationale, and the recommendation or outcome. It is the document against which an appeal can be filed, against which a development plan can be built, and against which the validity of the assessment can later be evaluated. The report serves multiple functions simultaneously: it communicates the outcome to the assessed person, it provides the decision-maker with the reasoning basis, it creates an organizational record, and it enables quality review of the assessment process.

## Properties
- **Evidence-anchored** — reports trace every conclusion to specific evidence
- **Criterion-referenced** — reports explain outcomes in terms of defined criteria, not impressions
- **Multi-audience** — different parts of a report serve different stakeholders
- **Actionable** — a good report enables the recipient to understand what happens next
- **Auditable** — reports must be structured to enable quality review and challenge

## Behavior
```
Given: documented evidence, criterion scores, and rationale
Apply: organize into a structured communication covering assessment purpose, methodology, evidence, scores, and outcome
Yield: a report that informs, enables action, and can be reviewed for quality
```

## Interactions
- **evidence** — evidence is the foundation of the report
- **scorecard** — scorecards are often embedded in reports
- **feedback** — developmental feedback is a specific type of report component
- **appeal** — reports are the document against which appeals are filed

## Failure Modes
- **Conclusory report** — states conclusions without evidence or reasoning
- **Technician report** — so focused on methodology that the human significance is lost
- **Euphemism-laden report** — so careful with language that the actual judgment is obscured
- **Report without follow-up** — excellent report, no defined next steps

## Composes Into
- **performance-review** — the assessment report is the formal output of a performance review
- **hiring-assessment** — candidate assessment reports inform hiring decisions
- **due-diligence-framework** — due diligence reports aggregate assessment findings
- **compliance-assessment** — compliance reports document regulatory findings

## uncode.it Analog
**result** (with full annotation) — An assessment report is `result` fully annotated: not just `Ok` or `Err` but `Ok(score: n, evidence: [...], criteria_applied: [...], recommendation: action)` or `Err(gap: specific_criterion, evidence: what_was_observed, recommendation: what_to_do)`. The report makes the `result` interpretable: the bare `Ok/Err` is the decision; the report is the complete reasoning chain that justifies it and enables the recipient to understand, accept, or challenge it.
