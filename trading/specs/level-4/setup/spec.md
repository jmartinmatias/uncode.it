---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: guard
---

# Setup — L4 Trading Primitive

## Primitive
The specific market configuration that, when present, signals a high-probability trade opportunity consistent with the strategy; the pattern that must be recognized before entry is considered.

## Role
A setup is the trader's entry gate. Without a recognized setup, no trade is taken — the market is simply observed. The setup is a defined pattern of conditions that the trader has validated, through backtesting or experience, precedes favorable price movement with higher-than-random frequency. The setup is not the trade itself; it is the precondition that makes the trade worth evaluating. Setups prevent the trader from entering randomly; they enforce pattern recognition as a prerequisite to risk-taking.

## Properties
- **Specificity** — a setup must be defined precisely enough to be recognized unambiguously; vague setups become rationalization tools
- **Historical validation** — setups should have documented win rates and average outcomes; they are not taken on intuition alone
- **Context dependence** — the same technical pattern has different reliability in different market regimes; setup validity is conditional on context
- **Patience requirement** — valid setups may appear infrequently; the discipline to wait for the setup rather than force a trade is critical
- **Documentation** — setups should be logged; over time, the log reveals which setups are most reliable and in which contexts

## Behavior
```
Given: continuous market observation with defined pattern recognition criteria
Apply: compare current market conditions to setup template
       if all setup conditions are met: escalate to entry criteria evaluation
       if conditions not met: continue observing; no action
Yield: either "setup confirmed — evaluate entry" or "no setup — continue watching"
```

## Interactions
- **signal** — the signal is the initial observation; the setup is the specific configuration of signals that constitutes a tradeable pattern
- **entry-criteria** — setup confirmation triggers entry criteria evaluation; setup is a necessary but not sufficient condition for entry
- **thesis** — the setup is the market expression of the thesis; the setup conditions define what the thesis looks like in practice
- **pattern recognition** — setups are patterns; the trader's job is to recognize them accurately

## Failure Modes
- **Setup-forcing** — recognizing a setup that is not fully present because the trader wants to trade; cherry-picking which conditions to satisfy
- **Setup overcount** — treating every minor condition as a setup; too many setups means no selectivity
- **Context blindness** — recognizing the technical setup without checking whether the broader market context supports it
- **Setup-criteria drift** — gradually changing setup criteria over time in response to recent trades; setups become whatever recent winners look like in retrospect

## Composes Into
- **entry-criteria** — setup is the first gate; entry criteria are the second gate
- **trade** — a recognized and confirmed setup initiates the trade process
- **trading-system** — setups are the pattern recognition layer of a complete trading system

## uncode.it Analog
**guard** — Setup is the guard: a condition that must evaluate to true before the computation (trade) proceeds. Just as a guard clause blocks a function from executing until its precondition is met, the setup blocks a trade from being initiated until the defined market configuration is present. The guard returns early if conditions are not met; the setup returns to observation mode until the setup appears.
