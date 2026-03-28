---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: compose
---

# Trend-Following — L3 Trading Primitive

## Primitive
Buy assets trending up, sell assets trending down; profit from the persistence of price momentum after a trend is established.

## Role
Trend-following is the oldest systematic edge in financial markets. Trends exist because information diffuses into prices slowly — early movers establish a trend, and subsequent information revelation extends it. Trend-followers enter after the trend is established (accepting a worse entry than the initiators) and exit when a reversal signal fires. The strategy has a characteristic payoff: many small losses when markets chop sideways, offset by occasional large gains when trends extend. It is the quintessential crisis-alpha strategy: tends to profit in the largest sustained moves, which correlate with market crises.

## Properties
- **Entry after establishment** — trend-followers do not pick tops or bottoms; they enter after a trend is clearly in progress
- **Momentum persistence** — the edge depends on trends persisting longer than chance would predict; empirically true across asset classes
- **Losses in ranges** — in sideways, range-bound markets, trend-following generates repeated small losses as each attempted breakout fails
- **Cut losses, run winners** — the risk management rule that makes trend-following viable: small losses when wrong, large gains when right
- **Diversification across assets** — trend-following on many uncorrelated assets smooths returns; the technique is a portfolio strategy

## Behavior
```
Given: a universe of tradeable assets with defined trend detection signals (e.g., 200-day moving average, 12-month return)
Apply: go long assets where price > trend indicator; go short assets where price < trend indicator
       exit long when price falls below trend indicator; exit short when price rises above
Yield: a portfolio that profits from sustained trending moves; incurs losses in choppy, directionless markets
```

## Interactions
- **momentum** — momentum is the statistical phenomenon; trend-following is the systematic technique for exploiting it
- **stop** — stops define the reversal signal; trend reversal confirmation is the exit criteria
- **signal** — the trend signal (moving average crossover, breakout, etc.) is the core detection mechanism
- **volatility** — position sizes are often volatility-adjusted: smaller position in high-vol assets, larger in low-vol

## Failure Modes
- **Trend identification lag** — trend entry is always late; excessive lag means profits eroded by the time entry occurs
- **Whipsaw** — choppy markets generate repeated entry/exit cycles at a loss; each one individually small, cumulatively significant
- **Crowded unwind** — when many trend-followers hold the same positions, exits can be violent and simultaneous
- **Regime insensitivity** — applying trend-following without adjusting for market regime; using a trending strategy in a ranging regime

## Composes Into
- **systematic** — trend-following is naturally systematic; the rules are mechanical and explicitly stated
- **macro** — trend-following is commonly applied to macro assets: commodities, currencies, bonds
- **long-short** — trend-following is inherently long-short: long trending up assets, short trending down assets

## uncode.it Analog
**compose** — Trend-following is function composition applied sequentially: signal(price) → filter(threshold) → apply(direction) → monitor → exit(reversal). The strategy chains these operations with the output of each becoming the input to the next, just as compose chains functions. The key composition is that the signal detection result drives the direction of subsequent operations.
