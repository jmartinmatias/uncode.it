---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: result Ok
---

# Commit — L1 Planning Primitive

## Primitive
Make the plan binding; the deliberate transition from draft to execution that creates accountability and stops further revision without new information.

## Role
Commit is the moment a plan stops being a planning exercise and becomes a contract. Before commit, everything is exploratory; after commit, deviation requires explanation. The commit operation is the most psychologically important in planning because it requires accepting that the plan is imperfect and proceeding anyway. Plans that are never committed are never executed. The planner who waits for certainty before committing waits forever.

## Properties
- **Irreversibility intent** — a commit is intended to be binding; it can be revised, but only with explicit acknowledgment that circumstances have changed
- **Shared acceptance** — a commit requires acceptance from all parties who are accountable for delivery
- **Clarity requirement** — you cannot commit to something undefined; commit requires that Define has already occurred
- **Trigger for accountability** — once committed, plan deviation requires justification; the commit is the baseline against which execution is measured
- **Uncertainty acknowledgment** — a commit is not a guarantee; it is a commitment to pursue the goal given current knowledge

## Behavior
```
Given: a drafted plan with defined goals, assigned actions, schedule, and accepted risks
Apply: commitment ceremony — all accountable parties explicitly accept the plan as binding
Yield: a committed plan with a baseline against which execution will be measured
```

## Interactions
- **define** — Commit requires prior Define; you cannot commit to an undefined goal
- **revise** — Commit and Revise are in tension; once committed, revision requires explicit justification
- **monitor** — monitoring begins at commit; the committed plan is the baseline
- **defer** — items deferred from the plan must be explicitly deferred, not silently dropped; commit makes omissions visible
- **assumption-log** — assumptions are finalized at commit time; post-commit assumption changes require plan revision

## Failure Modes
- **Pre-mature commitment** — committing before the plan has been adequately developed; sets up for early deviation
- **Commitment avoidance** — perpetual planning that never reaches commit; avoids accountability by keeping everything provisional
- **Unilateral commitment** — one party commits on behalf of others who have not accepted the commitment
- **Over-commitment** — committing to more than can reasonably be achieved; sets up for systematic underdelivery
- **Commit theater** — going through the motions of commitment without real accountability; the plan exists but nobody is actually held to it

## Composes Into
- **plan** — a committed plan is what a plan actually is; a draft is preparation
- **project-plan** — project initiation formalizes the commitment
- **accountability** — commitment creates the conditions for accountability
- **monitor** — monitoring requires a committed baseline to measure against

## uncode.it Analog
**result Ok** — Commit is `result Ok`: the plan is now the contract. Just as `Ok(value)` signals that a computation has succeeded and produced a value that can be depended upon, Commit signals that the plan has been validated and accepted as the basis for action. Returning `Ok` doesn't mean no errors will occur downstream — it means the preconditions have been met and execution can proceed.
