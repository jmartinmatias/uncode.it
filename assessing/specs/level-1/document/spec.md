---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: tap
---

# Document — L1 Assessment Primitive

## Primitive
Record evidence, scores, and rationale in a retrievable form.

## Role
Documentation converts assessment from an ephemeral act into an accountable record. An assessment that exists only in assessors' heads cannot be audited, cannot be challenged, and cannot be learned from. Documentation is what makes assessment defensible — when challenged, the documented record is the basis for response. It is what makes assessment improvable — patterns in documented assessments reveal systematic issues that cannot be seen in individual cases. It is also what makes assessment fair — the assessed person's right to understand why a judgment was rendered requires that the judgment be documented with its rationale. Documentation is not bureaucratic overhead; it is the foundation of assessment integrity.

## Properties
- **Evidence-linked** — documentation must connect scores to specific evidence; scores without evidence are not defensible
- **Contemporaneous** — documentation created at the time of assessment is more accurate than retrospective documentation
- **Retrievable** — documentation must be stored in a form that can be accessed when needed for challenge, audit, or analysis
- **Proportionate** — documentation depth should match assessment stakes; high-stakes decisions require fuller documentation

## Behavior
```
Given: completed observations, scores, and rationale
Apply: capture evidence, scores, and decision logic in a structured retrievable record
Yield: a documented assessment that can be reviewed, challenged, and learned from
```

## Interactions
- **evidence** — documentation captures evidence; the quality of documentation reflects the quality of evidence gathering
- **assessment-report** — documentation is the process; the assessment report is the artifact
- **appeal** — documented assessments enable challenge; undocumented ones cannot be meaningfully appealed
- **report** — reporting communicates documentation findings to stakeholders

## Failure Modes
- **Score-only documentation** — recording scores without evidence or rationale
- **Post-hoc rationalization** — creating documentation after the decision to justify rather than explain
- **Documentation theater** — completing required forms without genuine engagement
- **Confidentiality-access tension** — documentation too restricted to be used for development or challenge

## Composes Into
- **assessment-report** — documentation organized into a formal communication
- **portfolio-of-evidence** — accumulated documentation over time
- **appeal** — documentation is the basis on which appeals are evaluated
- **performance-management-system** — systematic documentation at organizational scale

## uncode.it Analog
**tap** (persistent) — Document is `tap` with persistence: it captures the output of the assessment pipeline at a specific point and writes it to durable storage. A regular `tap` is transient — it sees the value but doesn't keep it. A document tap is persistent: the evidence, scores, and rationale are written to a record that survives the session. This persistence is what makes assessment accountable: the record can be read later, by others, in different contexts, to evaluate whether the assessment was valid.
