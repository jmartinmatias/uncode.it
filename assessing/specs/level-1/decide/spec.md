---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: select
---

# Decide — L1 Assessment Primitive

## Primitive
Take an action based on the assessment outcome.

## Role
Decide is where assessment becomes consequential. The assessment process exists to enable better decisions: hire or not hire, pass or fail, invest or decline, develop or exit. Decide translates the assessment outcome into an action. Without decide, assessment is research; with decide, it is governance. The quality of the decide operation depends on the quality of everything upstream: invalid or unreliable assessment produces decisions that appear informed but are not. The decide operation also introduces new failure modes unique to the decision layer: ignoring assessment evidence, applying inconsistent decision rules, or failing to communicate the decision and its basis to the affected person.

## Properties
- **Assessment-based** — decisions should follow from assessment evidence; intuition-only decisions defeat the purpose of assessment
- **Proportionate** — the magnitude of the decision should match the quality and depth of the assessment
- **Timely** — delayed decisions create organizational and individual costs
- **Communicable** — the decision and its basis should be explainable to the affected person

## Behavior
```
Given: an assessment outcome (scores, judgments, recommendations)
Apply: select the action that the assessment recommends
Yield: a decision — hire/pass/approve/develop/exit — with documented basis and communication plan
```

## Interactions
- **outcome** — decide implements the outcome; it is the action that the outcome prescribes
- **judgment** — decide acts on judgment
- **appeal** — an appeal challenges a decision; the decide operation must have a built-in challenge mechanism for high-stakes decisions
- **report** — the decision is communicated through reporting

## Failure Modes
- **Assessment override** — overriding assessment evidence based on intuition or relationship
- **Paralysis by process** — treating the assessment process as complete in itself, never reaching a decision
- **Inconsistent decision rules** — applying different standards to different candidates based on characteristics unrelated to the assessment
- **Decision without communication** — making a decision and not informing the assessed person of the outcome and basis

## Composes Into
- **outcome** — decide produces the outcome
- **performance-management-system** — decision processes at organizational scale
- **due-diligence-framework** — systematic decisions based on systematic assessment
- **hiring-assessment** — the decision is the final step of hiring assessment

## uncode.it Analog
**select** — Decide is `select` applied to the action space: given the assessment result, which action should be taken? `select(outcome, action_map)` → `action`. The `action_map` is the decision rule: what assessment result leads to what action. Like `select`, the quality of the decide operation depends on the completeness of the action map (are all possible outcomes handled?) and the validity of the case conditions (do the decision rules actually match the assessment results to the right actions?).
