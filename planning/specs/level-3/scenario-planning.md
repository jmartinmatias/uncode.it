---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: split across possible input spaces
---

# Scenario Planning — L3 Planning Primitive

## Primitive
Develop multiple plausible future scenarios and plan responses to each; reduce surprise by preparing for a range of outcomes rather than betting on a single prediction.

## Role
Scenario planning is the technique for managing deep uncertainty — situations where the future has multiple plausible paths and single-point forecasting would produce false confidence. Instead of predicting which future will occur, scenario planning defines two to four plausible futures and prepares the organization to recognize and respond to each. The value is not in predicting correctly — it is in reducing the surprise cost and response time when reality arrives. Organizations that have done scenario planning respond to uncertainty faster than those who planned for a single future.

## Properties
- **Scenario count** — two to four scenarios; fewer collapses to a single path; more creates unmanageable complexity
- **Plausibility over probability** — scenarios must be plausible but need not be equally likely; one scenario may be 10x more probable but all deserve preparation
- **Distinctiveness** — scenarios must be genuinely different futures, not variations on a single theme; similar scenarios provide no additional preparation
- **Driver-based** — good scenarios are built around key uncertainty drivers (e.g., market growth rate + regulatory environment); scenarios represent combinations of driver outcomes
- **Action implications** — each scenario must produce different action implications; if all scenarios call for the same response, the scenarios are not distinct enough

## Behavior
```
Given: a planning horizon with significant uncertainty about key drivers
Apply: scenario construction — identify key uncertainties, create 2-4 distinct future scenarios, develop indicators that signal which scenario is unfolding
Yield: a scenario set with: narrative for each future, monitoring signals, pre-planned responses for each, and hedging actions that are valuable across scenarios
```

## Interactions
- **uncertainty** — scenario planning is the primary technique for managing deep uncertainty
- **assumption** — scenarios surface the key assumptions; which scenario is unfolding is visible only if you know what to watch for
- **contingency** — each scenario has a contingency-like pre-planned response
- **scenario-planning-system** — the system-level process that makes scenario planning continuous rather than periodic
- **risk-register** — risks in the risk register are often scenario-specific

## Failure Modes
- **Official future bias** — one scenario is treated as "real" and others as academic; defeats the purpose
- **Too-similar scenarios** — scenarios that differ only in magnitude (optimistic, base, pessimistic) rather than in nature; provides limited preparation
- **Scenario planning without indicators** — creating scenarios but not defining what observable signals indicate which scenario is unfolding
- **One-time exercise** — doing scenario planning once at plan initiation; scenarios become stale as the environment changes
- **Analysis without action** — sophisticated scenario work that does not translate into different actions

## Composes Into
- **strategic-plan** — strategic plans are often built around scenario analysis
- **scenario-planning-system** — the organizational system for ongoing scenario management
- **contingency-planning** — scenario planning produces the contingencies that contingency-planning maintains
- **risk-register** — scenario thinking feeds the risk identification process

## uncode.it Analog
**split across possible input spaces** — Scenario planning is `split` applied to possible futures: instead of one execution path, you prepare multiple parallel paths for multiple possible inputs. Just as exhaustive testing `split`s across input spaces to ensure the program handles all cases, scenario planning splits across future spaces to ensure the organization can handle all plausible outcomes. The "which scenario is unfolding?" question is the runtime dispatch: which path gets executed depends on which future arrives.
