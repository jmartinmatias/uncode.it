---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: result
---

# Report — L1 Assessment Primitive

## Primitive
Communicate assessment findings to relevant stakeholders.

## Role
Report is the operation that makes assessment outcomes useful. An assessment that remains inside the assessor's head or locked in a file serves no purpose. Reporting translates the internal reasoning chain — evidence, scores, judgments — into a communication calibrated to its audience. The employee receives a performance report that emphasizes development direction. The hiring manager receives a recommendation with evidence. The regulator receives a compliance audit. The student receives feedback on where they stand. Different audiences need different reports; the underlying assessment may be the same. Reporting is also where assessment accountability is realized: stakeholders can evaluate the quality of the assessment based on what the report reveals.

## Properties
- **Audience-calibrated** — different stakeholders need different information in different formats
- **Evidence-grounded** — reports derive from documented assessment; reports not grounded in evidence are opinions
- **Actionable** — a good assessment report enables the recipient to take a defined next action
- **Transparent** — the report should make the basis for conclusions visible, not just the conclusions

## Behavior
```
Given: a documented assessment with evidence, scores, and rationale
Apply: translate the assessment into a communication structured for the intended audience
Yield: a report that enables the audience to understand the findings and take appropriate action
```

## Interactions
- **document** — reporting requires documented assessment; report is the communication of documentation
- **outcome** — reporting communicates outcomes to stakeholders
- **feedback** — feedback is a specific form of reporting oriented toward development
- **assessment-report** — the structured artifact of the report operation

## Failure Modes
- **Report-evidence disconnect** — report conclusions not supported by documented evidence
- **Audience mismatch** — technical report to a non-technical audience; strategic summary to an operational audience
- **Delayed reporting** — findings communicated so late that actionability is lost
- **Euphemism inflation** — language so softened that the message is obscured

## Composes Into
- **assessment-report** — the formal artifact of the report operation
- **feedback** — a specific report oriented toward the assessed person's development
- **performance-management-system** — systematic reporting at organizational scale
- **compliance-assessment** — reports to regulatory bodies on compliance status

## uncode.it Analog
**result** (made visible) — Report is `result` surfaced to an audience. A `result` is the terminal value of a computation; a report is that `result` communicated to someone who can act on it. The key insight is that a `result` has no value if it is not seen. `Ok(hire, evidence_summary)` or `Err(not_qualified, specific_gaps)` — both are results, and both must be communicated clearly to be useful. The report operation is the difference between a `result` that exists and one that enables action.
