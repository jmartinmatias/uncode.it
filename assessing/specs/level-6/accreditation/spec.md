---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: validate
---

# Accreditation — L6 Assessment Primitive

## Primitive
External assessment of an organization's processes and outcomes against field standards.

## Role
Accreditation is certification applied to organizations rather than individuals. An accrediting body evaluates whether an institution — a university, hospital, school, laboratory, or certification organization — meets defined standards for processes, outcomes, and governance. Accreditation provides the quality infrastructure for entire fields: medical schools are LCME-accredited; hospitals are Joint Commission-accredited; laboratories are ISO 17025-accredited. The accreditation system works by making field standards external and authoritative — organizations cannot simply declare their own compliance; they must demonstrate it to independent reviewers. Accreditation is the highest form of quality assurance for institutions that produce other professionals or services.

## Properties
- **External** — accreditation is conducted by an independent body, not self-assessed
- **Standards-based** — accreditation evaluates against published field standards
- **Periodic** — accreditation has defined cycles (typically 3–10 years) with ongoing monitoring
- **Site-visit-including** — substantive accreditation includes on-site evaluation, not just document review
- **Consequences-carrying** — loss of accreditation has serious consequences for institutional viability

## Behavior
```
Given: an institution and defined accreditation standards
Apply: external reviewers evaluate institution processes and outcomes against standards through document review and site visits
Yield: accreditation status (full, conditional, probationary, denied) with findings and required improvements
```

## Interactions
- **quality-management-system** — accreditation evaluates whether QMS exists and is effective
- **certification-system** — accreditation is organizational certification
- **compliance-assessment** — regulatory accreditation is a compliance assessment
- **multi-rater** — accreditation review teams are multi-rater assessors

## Failure Modes
- **Compliance theater** — institutions performing for accreditation visits without genuine standard adoption
- **Standards lag** — accreditation standards lagging field evolution by years
- **Accreditor capture** — accrediting bodies captured by the institutions they are supposed to evaluate
- **Document-only evaluation** — site visits that review documentation without assessing actual practice

## Composes Into
- **quality-management-system** — QMS is a prerequisite for most accreditations
- **compliance-assessment** — regulatory compliance includes accreditation status
- **evaluation-theory** — program evaluation theory applies to accreditation design
- **evidence-based-practice** — accreditation should evaluate evidence of outcome quality

## uncode.it Analog
**validate** (at organizational scale) — Accreditation is `validate` applied to an institution's entire assessment and quality infrastructure: `validate(institution, field_standards)` → `{accredited | conditional | denied}`. Where individual certification validates a person's competence, accreditation validates the system that produces or assesses competent people. It is meta-validation: checking whether the institution's own quality systems are valid. An unaccredited institution claiming quality is a function claiming valid output without any external validation of the computation.
