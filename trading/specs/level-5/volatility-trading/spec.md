---
reviewed: 2026-03-28
level: L5
type: strategy
uncode_analog: variance
---

# Volatility-Trading — L5 Trading Primitive

## Primitive
Trade the volatility of assets rather than their price direction; profit from mispricings in implied vs. realized volatility or from volatility regime changes.

## Role
Volatility trading is a strategy that makes volatility itself — rather than price direction — the primary traded asset. Options prices encode the market's expectation of future volatility (implied volatility). When implied volatility differs significantly from subsequent realized volatility, the options trader who was on the right side profits. Volatility strategies include: selling implied vol when it is expensive (short volatility, earns the volatility risk premium), buying implied vol when it is cheap (long volatility, profits in crises), and trading the term structure of volatility.

## Properties
- **Implied vs. realized distinction** — implied volatility (what the market prices) and realized volatility (what actually occurred) are the two legs of the trade
- **Volatility risk premium** — implied vol is systematically higher than realized vol in equity markets; selling vol earns this premium as carry
- **Convexity** — options have convexity (gamma); volatility trading positions can profit from large moves in either direction
- **Regime sensitivity** — volatility strategies have very different risk profiles in low-vol vs. high-vol regimes; regime awareness is critical
- **Tail risk in short vol** — selling volatility earns steady premium income but is exposed to catastrophic loss in volatility spikes (VIX spikes from 15 to 80)

## Behavior
```
Given: options markets with implied volatilities and forecast of realized volatility
Apply: if implied_vol > expected_realized: sell options (receive premium); delta-hedge the directional exposure
       if implied_vol < expected_realized: buy options; profit from large moves
       if term structure is inverted: trade the curve (long short-dated, short long-dated)
Yield: P&L driven by the difference between implied and realized volatility; direction-neutral if delta-hedged
```

## Interactions
- **volatility** — the primary traded asset; the strategy's P&L is driven by volatility movements
- **hedge** — delta-hedging removes directional exposure; leaves pure volatility exposure
- **options** — the primary instrument for volatility trading
- **signal** — volatility forecasting signals drive the decision to be long or short implied vol

## Failure Modes
- **Short vol in crisis** — systematic short-vol strategies earn steady income and then suffer catastrophic losses in volatility spikes; Feb 2018 XIV blow-up
- **Vanna and volga neglect** — higher-order Greeks (sensitivity of delta to vol, sensitivity of vega to vol) create unexpected risk in large vol moves
- **Correlation spike in crisis** — volatility of different assets becomes highly correlated in crises; diversified vol strategies converge in stress
- **Term structure assumption** — assuming the vol term structure always normalizes; it can remain inverted or steepen further

## Composes Into
- **macro** — volatility is a macro asset class; global vol strategies span equity, rates, and FX
- **market-neutral** — delta-hedged vol trades are market-neutral
- **systematic** — volatility trading is well-suited to systematic implementation; option pricing models provide precise signals

## uncode.it Analog
**variance** — Volatility trading is trading variance directly: instead of trading the mean (price direction), the strategy trades the variance (dispersion of outcomes) as the primary quantity of interest. Just as variance measures the spread of a distribution rather than its center, volatility trading positions on the expected spread of future price outcomes rather than on the direction of the center.
