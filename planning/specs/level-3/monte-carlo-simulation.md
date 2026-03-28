---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: probabilistic sampling over execution paths
---

# Monte Carlo Simulation — L3 Planning Primitive

## Primitive
Run thousands of simulated project executions with probabilistic inputs to generate a probability distribution of completion dates and costs; replace false point estimates with honest probability ranges.

## Role
Monte Carlo simulation is the technique that converts planning's hidden uncertainty into visible probability distributions. Every task estimate is uncertain; every project is a composition of many uncertain estimates; the composition of uncertainties produces a distribution of outcomes far wider than any single estimate suggests. Monte Carlo makes this distribution visible: instead of "the project completes on November 15," it says "the project has a 50% probability of completing by November 15, 80% by December 3, and 95% by December 20." This is epistemically honest in a way that single-point estimates are not.

## Properties
- **Distribution inputs** — each task gets a probability distribution (triangular, normal, or custom), not a single estimate
- **Iteration count** — typically 1,000-10,000 simulations; more iterations increase precision but with diminishing returns
- **Correlation handling** — correlated tasks must be modeled with correlated distributions; independent simulation of correlated tasks underestimates variance
- **Output as distribution** — the output is a cumulative distribution of possible outcomes; the "answer" is a probability curve
- **Percentile selection** — project managers select which percentile to commit to (50th, 80th, 95th) based on risk tolerance

## Behavior
```
Given: a project network where each task has a duration distribution (min, most likely, max)
Apply: Monte Carlo simulation — sample from distributions, calculate project duration, repeat thousands of times
Yield: a probability distribution of project durations with confidence intervals at standard percentiles
```

## Interactions
- **estimate** — Monte Carlo requires range estimates (min/most-likely/max) rather than point estimates; it converts estimation honesty into schedule probability
- **critical-path-method** — Monte Carlo extends CPM by acknowledging that the critical path itself is uncertain; different simulations may show different critical paths
- **buffer** — Monte Carlo reveals how much buffer is needed to achieve a given confidence level
- **uncertainty** — Monte Carlo quantifies uncertainty rather than hiding it
- **risk-register** — risk events can be modeled as probabilistic step functions in Monte Carlo models

## Failure Modes
- **Point estimate masquerading** — using Monte Carlo with ranges that are really point estimates plus/minus 10%; produces false confidence in the distribution
- **Correlation blindness** — treating all task uncertainties as independent when they are correlated (e.g., all estimates from the same team are correlated through skill level)
- **Distribution selection error** — choosing input distributions that do not reflect actual task uncertainty (e.g., using symmetric normal when duration uncertainty is right-skewed)
- **P50 commitment** — committing to the 50th percentile, which means 50% probability of missing; appropriate only when overruns have symmetric consequences
- **Monte Carlo theater** — running the simulation but using P50 dates and calling them commitments; defeats the purpose

## Composes Into
- **critical-path-method** — probabilistic CPM
- **budget** — Monte Carlo applied to cost estimates produces cost distributions
- **project-plan** — Monte Carlo results inform the schedule commitments in the project plan
- **data-driven-planning** — Monte Carlo is a core technique of data-driven planning

## uncode.it Analog
**probabilistic sampling over execution paths** — Monte Carlo simulation samples from the distribution of possible execution paths through the project network. Just as Monte Carlo methods in computation estimate integrals by random sampling, planning Monte Carlo estimates the distribution of project outcomes by randomly sampling from the uncertainty distribution of each task. The output is not a single execution trace but a statistical picture of all possible traces.
