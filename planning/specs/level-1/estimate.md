---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: compare against known baselines
---

# Estimate — L1 Planning Primitive

## Primitive
Forecast the time, cost, and effort required for an action before it is executed; always uncertain, always biased toward optimism, and always better with explicit ranges.

## Role
Estimates are what make plans concrete. Without estimates, a plan has goals and actions but no timeline or budget. Estimation is inherently uncertain — you are predicting the future — but uncertainty does not excuse imprecision in thinking. Good estimation uses historical data, analogies, and systematic decomposition to produce ranges that are honest about uncertainty. Bad estimation produces false precision: a single number that implies certainty while hiding the spread of possible outcomes.

## Properties
- **Uncertainty acknowledgment** — estimates are predictions, not facts; every estimate has a distribution of possible outcomes
- **Range-based expression** — honest estimates express a range (best case, expected, worst case) rather than a single point
- **Decomposition dependency** — complex work must be decomposed before it can be estimated; estimates on large undifferentiated tasks are speculation
- **Systematic optimism** — humans systematically underestimate; adjustment is required; calibration data from past projects is the primary corrective
- **Separation from commitment** — an estimate is not a commitment; confusing them causes estimators to sandbag or get punished for honest uncertainty

## Behavior
```
Given: a decomposed task with defined scope and completion criteria
Apply: estimation technique — analogy, decomposition, expert judgment, or historical data
Yield: a range estimate with best/expected/worst case and stated assumptions
```

## Interactions
- **action** — estimates apply to specific actions; the estimate is the predicted resource consumption of an action
- **schedule** — estimates provide the duration inputs that schedule uses to place actions in time
- **buffer** — buffers are added to estimates to absorb the uncertainty that single-point estimates hide
- **monte-carlo-simulation** — the technique that converts a set of range estimates into a probability distribution of outcomes
- **rolling-wave** — the technique that improves estimate quality by deferring detailed estimation until work is closer

## Failure Modes
- **Planning fallacy** — systematic underestimation; most humans estimate that tasks will take 50-100% less time than they actually require
- **Point estimate disease** — providing a single number without a range; creates false confidence
- **Commitment conflation** — treating the estimate as a commitment; causes anchoring and punishes honesty
- **Top-down pressure** — executives provide target dates and work is estimated backward to fit; not estimation, reverse engineering
- **Missing overhead** — estimating the work but not the coordination, testing, documentation, and rework that accompany it

## Composes Into
- **budget** — the sum of resource estimates across all tasks
- **timeline** — built from time estimates applied to the sequenced task list
- **monte-carlo-simulation** — the technique that aggregates range estimates into outcome distributions
- **rolling-wave** — uses the insight that estimate quality improves as work approaches

## uncode.it Analog
**compare against known baselines** — Estimation is comparison: the estimate is derived by comparing the new task to known baselines. Just as `compare(a, b)` requires two things to compare, estimation requires both the task at hand and a reference class of similar past work. The estimate is how this task measures against that reference class, adjusted for differences. Without baselines, estimation is guessing.
