---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: tap + compare
---

# Monitor — L1 Planning Primitive

## Primitive
Track execution against the committed plan; detect deviation early enough to enable corrective action; the operation that closes the plan-execute-learn loop.

## Role
Monitor is what makes a plan a live instrument rather than a historical document. Without monitoring, a plan is consulted once at commitment and again at the deadline when everyone wonders what happened. With monitoring, variance is detected early, when corrective action is still possible. Monitoring is not surveillance — it is the systematic collection of information about whether reality is tracking against the plan, and the discipline to act on that information.

## Properties
- **Baseline requirement** — monitoring requires a committed baseline; you cannot detect deviation from a target that does not exist
- **Frequency matching** — monitoring frequency should match the pace of change; daily standups for weekly sprints, monthly reviews for quarterly plans
- **Threshold-based alerting** — not every deviation requires action; monitoring should trigger escalation only when variance exceeds defined thresholds
- **Leading indicators** — good monitoring uses leading indicators (inputs that predict future outcomes) not just lagging indicators (outcomes that report the past)
- **Non-interference principle** — monitoring observes without disrupting; excessive reporting overhead slows the execution it is meant to track

## Behavior
```
Given: a committed plan and an ongoing execution
Apply: observation at defined intervals; compare actual state to planned state; flag deviations beyond threshold
Yield: a real-time picture of plan health, with specific deviations identified and escalated
```

## Interactions
- **state** — monitoring observes current state and compares it to planned state
- **revise** — monitoring feeds revise; detected deviations trigger revision decisions
- **milestone** — milestones are the primary monitoring checkpoints; hitting or missing milestones is the most visible monitoring signal
- **risk-register** — monitoring watches for risk materialization as well as execution variance
- **commit** — monitoring requires a committed plan as its baseline; you cannot monitor against a draft

## Failure Modes
- **Monitoring theater** — creating dashboards and reports that nobody uses to make decisions
- **Lagging indicator reliance** — monitoring only outcomes (what already happened) rather than leading indicators (what predicts what is about to happen)
- **Threshold creep** — gradually expanding what counts as "acceptable deviation" until the plan is never triggered for review
- **Reporting overhead excess** — so much time spent producing status reports that execution capacity is impaired
- **Monitoring without acting** — detecting deviation and not acting; disconnects monitoring from its purpose

## Composes Into
- **integrated-planning-cycle** — monitoring is the mechanism that feeds the revision step in the planning cycle
- **project-management-office** — the PMO function includes systematic monitoring across the portfolio
- **risk-register** — monitoring actively watches for risk materialization
- **revise** — monitoring detection feeds the revise decision; they are adjacent operations in the plan execution loop

## uncode.it Analog
**tap + compare** — Monitor is `tap` + `compare`: observe the execution stream without interrupting it, and compare what you see against the expected value. Just as `tap(stream, logFn)` passes data through unchanged while recording it for inspection, monitoring observes execution without interfering. The `compare` comes when observed state is checked against planned state to detect drift.
