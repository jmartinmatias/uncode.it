---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: variance
---

# Volatility — L0 Trading Primitive

## Primitive
The magnitude and frequency of price movement over a defined period; uncertainty made measurable; the market's own measure of how wrong you can be.

## Role
Volatility is the fundamental measure of market uncertainty and the primary input to position sizing, options pricing, and risk management. High volatility means that even a correct directional thesis can result in being stopped out before it plays out. Low volatility compresses returns and makes spread costs more significant. Volatility itself can be traded — it is an asset class. Every risk model, every options price, and every stop placement depends on a volatility estimate.

## Properties
- **Historical vs. implied** — historical volatility is measured from past price changes; implied volatility is extracted from options prices as the market's forward expectation
- **Mean reversion** — volatility tends to revert toward its long-term mean; extreme volatility regimes are temporary in both directions
- **Clustering** — periods of high volatility are followed by more high volatility; low volatility periods cluster too (GARCH effect)
- **Asymmetry** — volatility spikes sharply on equity market declines and falls gradually on recoveries (leverage effect)
- **Term structure** — volatility differs by time horizon; short-dated and long-dated volatility do not always move together

## Behavior
```
Given: a time series of asset prices over a defined window
Apply: compute standard deviation of log returns, annualized
Yield: realized volatility in percent per year; input to risk models, position sizing, and options pricing
```

## Interactions
- **risk** — volatility multiplied by position size and time determines potential loss magnitude
- **spread** — market makers widen spreads in high volatility; trading costs increase
- **signal** — volatility regimes affect which strategies work; momentum tends to work in trending regimes, mean-reversion in range-bound low-vol regimes
- **stop** — stop distances must be calibrated to volatility; tight stops in high-vol environments produce excessive false exits
- **size** — position size should decrease as volatility increases to maintain constant dollar risk

## Failure Modes
- **Volatility blindness** — using fixed position sizes regardless of volatility; taking 3× more risk in high-vol periods
- **Regime assumption** — assuming current volatility regime is permanent; being unprepared for vol expansion or contraction
- **Historical as forecast** — treating recent historical volatility as an accurate prediction of future volatility; vol is not stationary
- **Correlation with crisis** — failing to account for the fact that volatility in individual assets spikes simultaneously in crises, destroying diversification

## Composes Into
- **risk** — volatility is the primary input to risk calculation
- **size** — position sizing formulas take volatility as input to maintain constant risk
- **volatility-trading** — strategies that trade volatility directly rather than using it as an input
- **options** — options prices are directly derived from volatility estimates

## uncode.it Analog
**variance** — Volatility is the variance of the result distribution: it quantifies how widely dispersed possible outcomes are around the expected value. Just as high variance in a computation means its output is unpredictable even given the same inputs, high volatility means price outcomes are widely dispersed even given a correct directional thesis. Risk management is the discipline of controlling variance in portfolio outcomes.
