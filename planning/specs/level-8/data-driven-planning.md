---
reviewed: 2026-03-28
level: L8
type: evolution
uncode_analog: replacing hardcoded constants with empirically calibrated values
---

# Data-Driven Planning — L8 Planning Primitive

## Primitive
Replace intuition-based estimates and decisions with historical execution data, analytics, and simulation; use what has actually happened to forecast what will happen and to surface the biases that intuition systematically introduces.

## Role
Data-driven planning is the evolution from planning-as-opinion to planning-as-empiricism. Human planners are systematically biased: they underestimate duration, overestimate velocity, remember their successes better than their failures, and anchor to round numbers. Historical execution data provides an objective corrective. When a team's actual delivery rate is recorded and their estimates are tracked against actuals, biases become visible, estimates improve, and plans become more reliable. Data-driven planning turns the planning process itself into a learning system.

## Properties
- **Historical grounding** — estimates are calibrated against actual historical performance, not intuition about theoretical performance
- **Bias surfacing** — systematic comparison of estimates to actuals reveals and corrects common planning biases
- **Velocity measurement** — teams track their actual throughput to calibrate future capacity estimates
- **Leading indicators** — data-driven planning identifies observable metrics that predict future performance before it is visible in lagging indicators
- **Continuous calibration** — as new actuals are recorded, models are recalibrated; accuracy improves over time

## Behavior
```
Given: historical execution data from completed projects and ongoing work
Apply: empirical calibration — compare historical estimates to actuals; identify systematic biases; build reference class models; apply to current estimates
Yield: estimates with empirically derived calibration factors and explicit confidence intervals based on historical spread
```

## Interactions
- **estimate** — data-driven planning improves the Estimate operation by providing historical baselines
- **monte-carlo-simulation** — Monte Carlo models populated with historical data produce more accurate distributions than models using only intuition
- **planning-toolchain** — data-driven planning requires toolchain support to capture execution data automatically
- **ai-augmented-planning** — AI augmentation extends data-driven planning with pattern recognition across large datasets
- **continuous-planning** — data-driven planning and continuous planning reinforce each other; continuous execution produces continuous data

## Failure Modes
- **Garbage in** — poor execution tracking produces poor data; data-driven planning on bad data is worse than intuition
- **Past-as-future** — using historical data without accounting for changes in team, technology, or domain that make the past a poor predictor
- **Metric obsession** — optimizing for the metrics that are measured rather than the outcomes that matter; Goodhart's Law
- **Data without judgment** — treating data as the complete answer; data requires interpretation and judgment to be useful
- **Outlier sensitivity** — small historical datasets where outliers distort distributions; need sufficient history for statistical validity

## Composes Into
- **monte-carlo-simulation** — data-driven inputs make Monte Carlo models more accurate
- **ai-augmented-planning** — AI augmentation is data-driven planning at scale
- **continuous-planning** — continuous planning produces the continuous data stream that data-driven planning requires
- **planning-toolchain** — data capture is a core toolchain requirement for data-driven planning

## uncode.it Analog
**replacing hardcoded constants with empirically calibrated values** — Data-driven planning replaces hardcoded planning constants (intuitive estimates, assumed velocities, rule-of-thumb durations) with empirically calibrated values derived from historical data. Just as replacing a hardcoded timeout constant with an empirically derived p99 latency measurement produces a more accurate and adaptive system, replacing intuitive planning constants with measured historical performance produces more accurate and adaptive plans.
