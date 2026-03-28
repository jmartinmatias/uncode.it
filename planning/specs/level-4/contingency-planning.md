---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: pre-compiled error handlers for known failure modes
---

# Contingency Planning — L4 Planning Primitive

## Primitive
Explicitly plan for identified risks; for each significant risk, define the trigger that activates the contingency and the alternative path to be executed; convert reactive scramble into prepared response.

## Role
Contingency planning is what separates organizations that manage crises from organizations that are managed by them. Every plan faces risks; the question is whether those risks have been thought through in advance. Contingency planning requires the discomfort of imagining failure while calm enough to think clearly — and doing the work of designing the response before it is needed. When the risk materializes, execution can begin immediately on a prepared plan rather than starting the planning process under pressure.

## Properties
- **Trigger specificity** — each contingency has a specific trigger condition; ambiguous triggers lead to delayed or non-activation
- **Pre-authorization** — contingency paths should be pre-authorized; waiting for approval during a crisis costs the time that contingency planning was designed to save
- **Resource pre-reservation** — contingencies that require resources must have those resources identified and reserved in advance
- **Communication plan** — activating a contingency requires communicating the change; the communication plan is part of the contingency
- **Scope specificity** — contingency plans address specific identified risks, not all possible failures; they are not general-purpose fallbacks

## Behavior
```
Given: a risk register with identified high-impact risks
Apply: contingency design — for each high-impact risk, define trigger, alternative path, pre-authorized decision maker, resource requirements, and communication plan
Yield: a contingency portfolio where each major risk has a prepared response ready to activate
```

## Interactions
- **risk-register** — the risk register is the source document for contingency planning; each major risk gets a contingency
- **contingency** — the contingency structure; contingency planning is the pattern that creates and maintains contingencies
- **scenario-planning** — scenario planning creates contingencies at the strategic level; contingency planning operates at the project level
- **pre-mortem** — the pre-mortem surfaces the risks that contingency planning must address
- **commit** — contingency plans should be developed and approved before the primary plan is committed

## Failure Modes
- **Contingency theater** — contingency plans created for compliance but never activated when triggers are met
- **Vague triggers** — contingencies with conditions like "if things go badly" rather than specific measurable triggers
- **Untested contingencies** — contingency plans that have never been rehearsed or reviewed; fail when activated
- **Resource overlap** — contingency paths that require the same resources as the primary path, which will be occupied when the contingency is needed
- **Cascade blindness** — contingency plans that address the immediate failure but not the downstream effects of switching paths

## Composes Into
- **contingency-plan** (L5) — the formal plan type dedicated to contingency and disaster planning
- **risk-register** — contingency planning populates the risk register with prepared responses
- **project-plan** — project plans include a contingency section
- **scenario-planning** — contingency planning at the strategic level is scenario planning

## uncode.it Analog
**pre-compiled error handlers for known failure modes** — Contingency planning is pre-compiled error handling: write the handler for each known error mode before the error occurs. Just as production code has specific error handlers for each anticipated error type rather than a single generic catch block, contingency planning creates specific prepared responses for each anticipated failure mode rather than general-purpose "we'll figure it out" responses.
