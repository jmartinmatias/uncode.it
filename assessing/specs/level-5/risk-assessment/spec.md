---
reviewed: 2026-03-28
level: L5
type: assessment-type
uncode_analog: guard
---

# Risk Assessment — L5 Assessment Primitive

## Primitive
Evaluation of the probability and impact of adverse outcomes; produces a risk register.

## Role
Risk assessment is the systematic evaluation of what might go wrong, how likely it is, and what the consequences would be. It is the foundational practice of risk management: you cannot manage what you haven't assessed. Risk assessment applies across domains — financial, operational, safety, reputational, strategic — and its outputs drive resource allocation for risk mitigation. The core framework is P × I: probability times impact, producing an expected harm value that can be compared across risks and used to prioritize mitigation. But risk assessment is more than calculation: it requires expert judgment about likelihood and consequence in conditions of genuine uncertainty. The failure of risk assessment is usually not computational — it's a failure to identify the risk in the first place (unknown unknowns), or a systematic underestimation of tail risks.

## Properties
- **Probability-and-impact** — risk assessment requires both dimensions; impact without probability is scare-mongering; probability without impact misses magnitude
- **Register-producing** — risk assessment produces a documented register of identified risks with their P×I ratings
- **Uncertainty-acknowledging** — risk assessments must distinguish between risk (known probabilities) and uncertainty (unknown probabilities)
- **Dynamic** — risks change; risk assessment requires periodic updating
- **Mitigating-action-linked** — risk assessment that doesn't drive mitigation is academic

## Behavior
```
Given: a domain, a system, or a decision under consideration
Apply: identify potential adverse outcomes; estimate probability and impact; calculate expected harm
Yield: a risk register with prioritized risks, mitigation responsibilities, and monitoring plan
```

## Interactions
- **risk-based** — risk-based is the assessment pattern; risk assessment is the technique
- **due-diligence-framework** — due diligence is risk assessment applied to major decisions
- **compliance-assessment** — regulatory risk assessment often leads to compliance requirements
- **organizational-health** — organizational risk assessment includes cultural and operational risks

## Failure Modes
- **Unknown unknown blindness** — risk assessment missing risks not previously imagined
- **Probability-impact decoupling** — ranking risks by probability alone or impact alone
- **Assessment-without-action** — risk register produced but no mitigation decisions
- **Systematic overconfidence** — probability estimates consistently too optimistic

## Composes Into
- **due-diligence-framework** — risk assessment is the core of due diligence
- **compliance-assessment** — risk-based compliance assessment
- **risk-based** — the assessment pattern where risk drives assessment depth
- **evaluation-theory** — systematic evaluation of risk consequences

## uncode.it Analog
**guard** (failure-preventing) — Risk assessment is the design of the `guard` system: `guard(P*I < threshold, proceed)`. Risk assessment identifies what conditions would make the `guard` fire and estimates the probability and cost of those conditions. A risk register is documentation of all the `guards` that should be in place and the reasoning for each threshold. Without risk assessment, the organization runs without designed `guards` — processes proceed until something fails, rather than being stopped before the failure occurs.
