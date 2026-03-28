---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: Err probability in the execution path
---

# Risk — L0 Planning Primitive

## Primitive
A future event or condition that could prevent goal achievement; measured as probability times impact and requiring explicit mitigation or contingency planning.

## Role
Risk is the future face of uncertainty. Where uncertainty is the general condition of not knowing, risk is the specific subset with negative consequences for goal achievement. Every plan operates in a risk environment. The planner's task is not to eliminate risk (impossible) but to identify it explicitly, quantify it as honestly as possible, assign ownership, and decide — consciously — whether to accept, mitigate, transfer, or contingency-plan for each risk. Plans that do not account for risk are not optimistic — they are incomplete.

## Properties
- **Two-dimensional** — risk = probability × impact; a high-probability low-impact risk may deserve less attention than a low-probability catastrophic one
- **Identifiability** — many risks can be identified through systematic analysis before they materialize; pre-identification is the primary risk management leverage point
- **Mitigation possibility** — many risks can be partially mitigated (reduced probability or reduced impact) through specific actions; mitigation is distinct from avoidance
- **Cascade potential** — risks rarely occur in isolation; one risk materializing can trigger others
- **Residual risk** — after mitigation, some risk always remains; the goal is acceptable residual risk, not zero risk

## Behavior
```
Given: a plan and the environment in which it will execute
Apply: risk identification — enumerate events that could prevent goal achievement, with probability and impact estimates
Yield: a risk register with identified risks, owners, mitigation actions, and contingency triggers
```

## Interactions
- **uncertainty** — risk is the negative-consequence subset of uncertainty
- **assumption** — violated assumptions are a primary risk source; every assumption is a potential risk
- **contingency** — the pre-planned response to a specific risk if it materializes
- **risk-register** — the structure that collects and tracks all identified risks
- **pre-mortem** — the technique that surfaces risks by imagining failure

## Failure Modes
- **Risk theater** — producing a risk register that looks thorough but is never consulted; compliance without practice
- **Probability anchoring** — underestimating risk probability because the planner does not want the risk to be real
- **Risk tunnel vision** — identifying risks within the planner's domain while ignoring systemic or external risks
- **Mitigation confusion** — confusing mitigation (reducing probability or impact) with contingency (what to do if it happens anyway)
- **Black swan blindness** — only identifying risks similar to past experience; missing novel risks

## Composes Into
- **risk-register** — the structure that collects all identified risks
- **contingency** — the pre-planned response to specific risks
- **contingency-planning** — the pattern of explicit planning for risk scenarios
- **pre-mortem** — the technique for surfacing unidentified risks

## uncode.it Analog
**Err probability in the execution path** — Risk is the `Err` branch probability: the likelihood that this step in the execution path returns an error rather than the expected value. Like error handling in robust code, risk management is not about preventing all errors — it is about ensuring that when errors occur, the system has a defined and tested response. A plan with no risk register is code with no error handling.
