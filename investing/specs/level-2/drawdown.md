---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: Err
---

# Drawdown — L2 Investing Primitive

## Primitive
The peak-to-trough decline in portfolio value over a period; the measure of how much the investor has lost from the high point, and the stress test of conviction and process.

## Role
Drawdown is the adversarial condition that separates investors from speculators. Every investment strategy that produces above-average returns has experienced significant drawdowns; the investor's job is to distinguish between drawdown that is a temporary price dislocation (hold) and drawdown that signals thesis failure (exit). Drawdown also serves as a portfolio stress test: an investor who cannot emotionally tolerate a 40% drawdown should not hold a portfolio capable of generating it, regardless of the long-term expected returns.

## Properties
- **Peak reference** — drawdown is measured from the most recent portfolio high; a portfolio at $1M that falls to $600K is in a 40% drawdown
- **Duration dimension** — drawdown has a time component: depth (how far) and duration (how long); prolonged drawdowns are psychologically more damaging than sharp ones
- **Recovery asymmetry** — a 50% drawdown requires a 100% gain to recover; a 33% drawdown requires a 50% gain; the mathematics of loss are asymmetric
- **Maximum drawdown** — the largest peak-to-trough decline over a measurement period; the standard risk measure for strategy evaluation
- **Drawdown vs. permanent loss** — most drawdowns are temporary price declines in businesses with intact value; permanent loss occurs only when the underlying asset is genuinely destroyed
- **Behavioral test** — drawdown reveals whether the investor's stated risk tolerance matches their actual risk tolerance

## Behavior
```
Given: a portfolio with a peak value at some previous point in time
Apply: current portfolio value subtracted from peak value, expressed as a percentage
Yield: current drawdown percentage, with duration in days since the peak
```

## Interactions
- **risk** — drawdown is the realized expression of risk; managing risk means limiting drawdown depth and duration
- **hold** — drawdown is the condition that makes hold hardest; the primary behavioral test of the hold operation
- **thesis** — thesis integrity during drawdown is the key question; hold if intact, exit if broken
- **compounding** — deep drawdown interrupts compounding and requires above-average returns just to recover to zero
- **permanent-capital-loss-avoidance** — the philosophy that places the greatest weight on limiting maximum drawdown

## Failure Modes
- **Drawdown-triggered selling** — exiting positions during drawdown because the decline is emotionally uncomfortable, not because the thesis has changed
- **Drawdown normalization** — becoming comfortable with large drawdowns through familiarity; maximum drawdown is always a relevant risk metric
- **Drawdown recovery illusion** — recovering to the previous peak does not mean the drawdown was without cost; the time spent recovering was time not compounding forward

## Composes Into
- **risk-monitoring** — drawdown is the primary metric tracked in risk monitoring
- **permanent-capital-loss-avoidance** — the philosophy built around limiting drawdown
- **performance-attribution** — drawdown is attributed to specific positions and decisions

## uncode.it Analog
**Err accumulated** — Drawdown is `Err` accumulated across time: the running total of negative results that have not yet been reversed by subsequent positive results. Like a `Result` chain where `Err` values compound until an `Ok` sequence reverses the trend, drawdown accumulates until recovery and then resets. The depth and duration of the `Err` state is what drawdown measures.
