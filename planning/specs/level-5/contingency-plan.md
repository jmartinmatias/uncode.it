---
reviewed: 2026-03-28
level: L5
type: plan-type
uncode_analog: pre-compiled disaster recovery runbook
---

# Contingency Plan — L5 Planning Primitive

## Primitive
A documented response to specific failure scenarios — disaster recovery, business continuity, crisis response — activated when defined trigger conditions are met; the plan that runs when the primary plan cannot.

## Role
The contingency plan is the insurance policy of planning. Most of the time, it is not needed. When it is needed, it must be ready to activate immediately — because the moment a contingency plan is needed is usually a moment of significant stress and time pressure. Contingency plans are created when calm, with time to think through alternatives, by people who are not yet in crisis mode. They are activated by others, possibly under extreme pressure, who need clear, tested instructions.

## Properties
- **Scenario specificity** — each contingency plan addresses a specific scenario (data center failure, key person departure, supplier default); not a general-purpose "things go wrong" plan
- **Trigger definition** — the plan specifies the exact conditions that activate it; ambiguous triggers produce hesitation during crises
- **Step-by-step instructions** — contingency plans are executed under stress; they must be unambiguous enough for anyone to follow
- **Pre-authorized decisions** — contingency plans pre-authorize decisions to avoid requiring approvals during a crisis
- **Test cadence** — contingency plans that are never tested are untested assumptions; they must be drilled periodically

## Behavior
```
Given: an identified high-impact failure scenario with a specific trigger
Apply: contingency design — map the scenario, design the response, pre-authorize decisions, assign roles, test the plan
Yield: a documented, tested contingency plan ready to activate when trigger conditions are met
```

## Interactions
- **risk-register** — contingency plans address the highest-impact risks in the risk register
- **contingency** — the contingency atom; the contingency plan is the formal document that specifies multiple contingencies for a scenario
- **contingency-planning** — the pattern; the contingency plan is the product
- **scenario-planning** — scenario planning at the strategic level produces the scenarios that contingency plans address
- **assumption** — contingency plans contain their own assumptions that must be validated

## Failure Modes
- **Untested plans** — contingency plans that have never been rehearsed; fail when activated due to gaps discovered only in practice
- **Stale plans** — contingency plans that were accurate when written but have not been updated; people, systems, and processes referenced no longer exist
- **Over-trigger sensitivity** — plans that activate on ambiguous triggers; cause unnecessary disruption
- **Under-trigger sensitivity** — plans with triggers so specific they are never activated; protection that never deploys
- **Single point of failure in the contingency** — the contingency plan requires a specific person who may not be available when the scenario occurs

## Composes Into
- **risk-register** — contingency plans are the execution arm of the risk register
- **integrated-planning-cycle** — contingency plan review is part of the planning cycle
- **planning-toolchain** — contingency plans are often stored in the planning toolchain with runbook infrastructure

## uncode.it Analog
**pre-compiled disaster recovery runbook** — The contingency plan is a disaster recovery runbook: a pre-compiled set of instructions that can be executed immediately when a failure scenario is detected. Just as a well-maintained incident response runbook contains step-by-step procedures for each failure mode (database down, network partition, security breach), a contingency plan contains step-by-step procedures for each planning failure scenario. The compilation happens before the incident; execution happens during it.
