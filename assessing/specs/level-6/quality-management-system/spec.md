---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: guard
---

# Quality Management System — L6 Assessment Primitive

## Primitive
ISO 9001 and variants; systematic processes for ensuring product and service quality.

## Role
A quality management system (QMS) is the organizational infrastructure for defining, measuring, and maintaining quality standards across all processes. ISO 9001 is the dominant international framework; sector-specific variants include ISO 13485 (medical devices), AS9100 (aerospace), and IATF 16949 (automotive). A QMS makes quality assessment systematic rather than ad-hoc: every process has defined quality criteria, every output is assessed against those criteria, nonconformances are documented and analyzed, and the system itself is subject to ongoing improvement. The key QMS insight is that quality cannot be inspected into a product — it must be designed into the process. Assessment is the feedback mechanism that reveals whether the process is producing the required quality and where it is not.

## Properties
- **Process-oriented** — QMS assesses processes, not just outputs
- **Documented** — quality requirements, procedures, and assessment records are systematically documented
- **Nonconformance-tracking** — deviations from quality standards are tracked and analyzed for root cause
- **Continuous-improvement** — QMS is driven by the PDCA cycle (Plan-Do-Check-Act)
- **Externally-auditable** — ISO certification requires third-party audit of QMS implementation

## Behavior
```
Given: an organization's processes and defined quality standards
Apply: assess process conformance and output quality against standards; document nonconformances; drive corrective action
Yield: a systematic quality assessment infrastructure that drives continuous improvement
```

## Interactions
- **criterion** — quality standards are the criteria for QMS assessment
- **audit** — regular internal and external audits are the primary QMS assessment events
- **compliance-assessment** — QMS compliance assessment is required for certification
- **accreditation** — ISO certification is a form of external QMS accreditation

## Failure Modes
- **Documentation theater** — procedures documented but not followed; assessment finds conformance on paper only
- **Audit-only quality** — quality maintained for certification audits, not for customer value
- **Root cause avoidance** — nonconformances corrected without addressing root causes; problems recur
- **QMS-business disconnect** — QMS running as parallel bureaucracy rather than integrated into business processes

## Composes Into
- **accreditation** — QMS certification is a form of organizational accreditation
- **compliance-assessment** — QMS compliance is formally assessed
- **risk-assessment** — QMS includes risk-based thinking
- **continuous-assessment** — QMS drives continuous quality monitoring

## uncode.it Analog
**guard** (systematic) — A QMS is a system of `guards` designed into every significant organizational process: `guard(output_meets_quality_criteria, release_to_next_stage)`. The QMS specifies which guards exist, what criteria they evaluate, and what happens when the guard fails. ISO 9001 is essentially a specification for what a comprehensive organizational `guard` system must look like — covering processes from customer requirements through design, production, delivery, and continuous improvement.
