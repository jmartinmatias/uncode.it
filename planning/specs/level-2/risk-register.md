---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: list of Err probabilities with handlers
---

# Risk Register — L2 Planning Primitive

## Primitive
A documented, maintained list of identified risks with their probability, impact, owner, mitigation actions, and contingency triggers; the plan's explicit ledger of what could go wrong.

## Role
The risk register transforms risk management from reactive firefighting into proactive preparation. By forcing explicit documentation of each risk — who owns it, how likely it is, what the impact would be, what is being done about it — the risk register creates accountability for risk management before risks materialize. A well-maintained risk register is also a learning asset: over time, it reveals which risk categories recur, how accurate probability estimates were, and which mitigations were effective.

## Properties
- **Completeness aspiration** — the register should capture all material risks; the most dangerous risks are the ones not on the register
- **Living document** — the risk register must be updated as new risks emerge, probabilities change, and mitigations execute
- **Owner assignment** — every risk has an owner responsible for monitoring and mitigation; unowned risks are unmanaged risks
- **Probability × impact matrix** — risks are prioritized by their expected severity; high-probability high-impact risks receive the most attention
- **Mitigation vs. contingency distinction** — mitigation reduces probability or impact before the risk materializes; contingency is the response if it materializes anyway

## Behavior
```
Given: a plan with identified risks from risk identification sessions
Apply: risk documentation — record each risk with description, probability, impact, owner, mitigation actions, triggers, and contingency
Yield: a structured risk register reviewed at defined intervals and updated as conditions change
```

## Interactions
- **risk** — the register collects all identified risks; it is the structural home for the risk atom
- **assumption-log** — assumption violations are a major risk source; the two documents are related
- **contingency** — each major risk in the register has a linked contingency plan
- **monitor** — monitoring watches for risk materialization indicators; the risk register defines what to watch for
- **pre-mortem** — the technique that populates the risk register by imagining failure

## Failure Modes
- **Point-in-time creation** — risk register created at project kickoff and never updated; stale by month two
- **Formatting compliance** — filling out the register because it is required, not because anyone will act on it
- **Probability anchoring** — risks identified but probabilities set too low because the team doesn't want to acknowledge the true likelihood
- **Risk-without-owner** — every risk lists "team" as owner; unowned risks are not managed
- **Missing materialization conditions** — risks documented without specific monitoring indicators; nobody knows when to escalate

## Composes Into
- **plan** — the risk register is a required component of a complete plan
- **project-management-office** — PMOs often maintain portfolio risk registers aggregating individual project risks
- **contingency-planning** — the pattern that creates contingencies for the risks in the register
- **integrated-planning-cycle** — risk register review is a standard agenda item in the planning review cadence

## uncode.it Analog
**list of Err probabilities with handlers** — The risk register is a `list` of `(Err, probability, handler)` tuples: each entry names a possible failure mode, estimates how likely it is, and specifies what to do if it occurs. Just as comprehensive error handling in robust code documents every possible error condition and provides a handler for each, the risk register documents every foreseeable failure condition and provides a mitigation and contingency handler for each.
