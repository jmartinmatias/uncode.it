---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: fallback (ready to activate on Err)
---

# Contingency — L2 Planning Primitive

## Primitive
A pre-planned alternative path activated when a primary path fails; converts reactive scramble into prepared response when identified risks materialize.

## Role
Contingency is the difference between a robust plan and a brittle one. A plan with no contingencies is a bet that everything will go right. That bet loses regularly. Contingency planning acknowledges that specific risks may materialize and prepares a response in advance — while calm, with time to think, before the crisis. The contingency plan is activated at a defined trigger, not improvised under pressure. The act of creating contingencies also forces honest risk thinking: you cannot write a contingency without first admitting that the primary path might fail.

## Properties
- **Pre-planning** — contingencies are planned before the risk materializes; the value is in preparation, not improvisation
- **Trigger definition** — a contingency must have a defined activation trigger; "if X happens, activate contingency Y"
- **Resource reservation** — contingency paths often require resources that must be reserved; contingencies without reserved capacity may be unavailable when needed
- **Scope specificity** — each contingency addresses a specific identified risk; general-purpose contingencies are too vague to activate usefully
- **Rehearsal** — complex contingencies should be rehearsed; untested contingencies often fail when activated under stress

## Behavior
```
Given: an identified risk with a defined probability and impact
Apply: contingency design — create an alternative execution path activated if the risk materializes, with defined trigger and reserved resources
Yield: a standby plan that reduces the impact of risk materialization from catastrophic to managed
```

## Interactions
- **risk** — contingencies address specific risks; every high-impact risk should have a contingency
- **risk-register** — the risk register documents which contingencies exist for which risks
- **contingency-planning** — the pattern that systematically creates contingencies for identified risks
- **buffer** — buffer is generic capacity reserve; contingency is purpose-specific reserve for named risks
- **assumption** — violated assumptions are a common trigger for contingency activation

## Failure Modes
- **Vague contingency** — "we'll figure it out if X happens" is not a contingency
- **Untriggered contingency** — a contingency without a defined trigger; when the risk materializes, nobody knows when to activate the plan
- **Resource-free contingency** — a contingency that requires resources that have not been reserved; unavailable when needed
- **Cascade ignorance** — contingency plans that address the immediate risk but not the downstream effects of activating the alternative path
- **Contingency collapse** — the backup plan has the same single point of failure as the primary; not actually an alternative

## Composes Into
- **risk-register** — the risk register documents contingencies alongside their corresponding risks
- **contingency-plan** (L5) — the formal plan type dedicated to contingency and disaster response
- **contingency-planning** (L4) — the pattern of systematically creating contingencies
- **scenario-planning** — scenario planning creates contingencies for multiple future scenarios

## uncode.it Analog
**fallback** — Contingency is a `fallback`: the alternative execution path that is ready to activate when the primary path returns `Err`. Just as `result.unwrap_or_else(fallback_fn)` provides a pre-defined response when the primary computation fails, a contingency provides a pre-defined response when the primary plan path fails. The fallback is defined before it is needed, not invented when the error occurs.
