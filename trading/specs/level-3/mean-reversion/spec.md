---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: retry
---

# Mean-Reversion — L3 Trading Primitive

## Primitive
Buy assets below their historical mean, sell assets above it; profit from temporary deviations that return to equilibrium.

## Role
Mean-reversion exploits the tendency of prices to overreact to short-term news and then partially reverse. Where trend-following bets on persistence, mean-reversion bets on correction. The edge comes from overreaction: investors push prices too far in one direction, creating a temporary mispricing that fades as the initial catalyst is absorbed. Mean-reversion has a characteristic payoff profile opposite to trend-following: many small wins and occasional large losses when mean-reversion fails and a trend begins. It tends to perform well in calm markets and poorly in crisis when overreactions become trends.

## Properties
- **Mean definition** — the mean must be explicitly defined: a moving average, a fundamental value measure, a pairs spread; "mean" without specification is not actionable
- **Deviation threshold** — entry only occurs when deviation exceeds a defined threshold (e.g., 2 standard deviations); small deviations offer poor risk-reward
- **Reversion target** — profit target is mean reversion, not trend continuation; exits should be at the mean, not beyond it
- **Speed sensitivity** — the technique works on specific time horizons; reversion expected over days has different parameters than reversion expected over weeks
- **Regime dependence** — mean-reversion fails when what appears to be mean-reversion is actually the beginning of a new trend

## Behavior
```
Given: an asset with a defined mean M and current price P
Apply: if (P - M) / σ > threshold: sell (expect reversion toward M)
       if (P - M) / σ < -threshold: buy (expect reversion toward M)
       exit when price returns to M or exceeds stop
Yield: profit when price reverts to mean; loss when deviation extends (trend begins instead of reverting)
```

## Interactions
- **signal** — the deviation signal is the trigger; the z-score of the deviation is the signal magnitude
- **volatility** — deviation thresholds must be expressed in volatility units (z-score); nominal deviations are meaningless
- **stop** — critical in mean-reversion; a deviation that keeps extending is a trend, not a reversion; stop prevents catastrophic loss
- **pairs-trading** — pairs-trading is mean-reversion applied to the spread between two related assets

## Failure Modes
- **Trend start misclassified** — the deviation is not mean-reversion but the beginning of a new sustained trend; the strategy adds to a losing position
- **Mean drift** — the historical mean is not stable; the "mean" the strategy is reverting to no longer represents equilibrium
- **Size escalation** — doubling position as it moves adversely ("it's even cheaper now"); risk increases exactly when thesis is most in doubt
- **No stop** — mean-reversion without a stop is unlimited risk; a trend that doesn't revert grows indefinitely

## Composes Into
- **pairs-trading** — mean-reversion applied to the spread between two related instruments
- **statistical-arbitrage** — systematic mean-reversion across a basket of assets
- **market-neutral** — mean-reversion is naturally hedged; the deviation trade often has low market exposure

## uncode.it Analog
**retry** — Mean-reversion is retry toward the mean: when price deviates from mean (Err condition), the strategy retries the equilibrium state by entering against the deviation, expecting the system to return to its baseline state. Just as retry assumes a transient failure and re-attempts the operation with the expectation of success, mean-reversion assumes a transient price deviation and re-establishes the expected equilibrium trade, expecting prices to correct.
