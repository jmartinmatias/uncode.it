---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: guard
---

# Compliance Assessment — L6 Assessment Primitive

## Primitive
Evaluation of adherence to regulatory, legal, or policy requirements.

## Role
Compliance assessment evaluates whether an organization, process, or individual meets the requirements defined by external authorities — regulators, legislators, standards bodies — or internal policies. It is criterion-referenced by definition: either you comply with the requirement or you don't. Compliance assessment is also risk-based: organizations prioritize assessment depth by the severity of consequences for non-compliance. In regulated industries (banking, pharmaceuticals, healthcare, aviation), compliance assessment is not optional — it is the baseline for operating. The compliance function exists to ensure that assessment is systematic rather than reactive: finding compliance failures through systematic assessment rather than through consequences.

## Properties
- **Criterion-referenced** — compliance either meets requirements or it doesn't
- **Requirement-specific** — each compliance assessment evaluates specific regulatory or policy requirements
- **Risk-proportionate** — assessment depth scales with the risk of non-compliance
- **Documented** — compliance findings must be documented for regulatory review
- **Corrective-action-linked** — findings must drive documented remediation

## Behavior
```
Given: applicable regulatory or policy requirements
Apply: assess processes, controls, and outcomes against each requirement
Yield: a compliance status for each requirement with evidence and, for non-conformances, required corrective actions
```

## Interactions
- **criterion** — regulatory requirements are the criteria for compliance assessment
- **risk-based** — compliance assessment prioritizes high-risk requirements
- **quality-management-system** — QMS includes compliance assessment for applicable standards
- **accreditation** — compliance assessment is a component of accreditation

## Failure Modes
- **Paper compliance** — documenting compliance without genuine adherence
- **Minimum compliance** — meeting the letter of requirements without the spirit
- **Reactive compliance** — addressing compliance failures only after regulatory action
- **Scope creep** — expanding compliance requirements without corresponding resources

## Composes Into
- **quality-management-system** — QMS includes compliance management
- **accreditation** — accreditation evaluates compliance with field standards
- **due-diligence-framework** — compliance status is a due diligence domain
- **risk-assessment** — compliance risk is a key risk assessment category

## uncode.it Analog
**guard** (regulatory) — Compliance assessment is a `guard` set by external authority rather than internal design: `guard(meets_regulatory_requirement, permitted_to_operate)`. The requirements are not chosen by the organization; they are imposed. Compliance assessment determines whether all externally-set `guards` pass. Non-compliance is a `guard` failure with external consequences — fines, license revocation, or operational shutdown. The compliance function's purpose is to find `guard` failures internally, before the regulator finds them externally.
