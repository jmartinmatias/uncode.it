---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: loop
---

# Scalping — L3 Trading Primitive

## Primitive
Execute very short holding periods with small profit targets and high trade frequency; aggregate many small gains into a significant total.

## Role
Scalping extracts value from micro-scale price movements — moves measured in ticks, not points. The edge in scalping is not analytical insight into company value or macro trends; it is execution speed, order book reading, and consistency of a very small but repeatable edge across many trades. Scalping is viable only where transaction costs are extremely low (preferably negative, from maker rebates), execution latency is minimal, and the trader or algorithm can read order flow to predict very short-term price direction. At the extreme, scalping merges with market-making and high-frequency trading.

## Properties
- **Holding period** — seconds to minutes; the trade thesis expires if not confirmed in seconds
- **Profit target** — 1-5 ticks per trade; small absolute gains, large cumulative gains from frequency
- **Trade frequency** — tens to hundreds of trades per day; statistical edge requires high sample size
- **Transaction cost dominance** — at small profit targets, spread and commissions are large relative to the target; edge must exceed these consistently
- **Execution quality dependence** — at this time scale, poor fills destroy the edge; execution infrastructure is the competitive advantage

## Behavior
```
Given: a liquid instrument with tight spreads, real-time order book data, and ultra-low transaction costs
Apply: identify very short-term directional signal (order flow imbalance, level absorption, tape reading)
       enter in the signal direction; exit at 1-3 tick profit target OR immediately on signal failure
Yield: high win rate (70%+), small wins, very small losses; large trade count accumulates significant P&L
       — a single missed stop or poor fill can negate many winning trades
```

## Interactions
- **spread** — scalping profit targets are often 1-2× the spread; must earn back the spread plus commission on every winning trade
- **execute** — execution quality is the primary competitive variable; best fills determine profitability
- **order-flow** — scalpers read order flow to predict very short-term direction; order-flow analysis is the core edge
- **market-making** — scalping and market-making overlap; both profit from very short-term price relationships

## Failure Modes
- **Transaction cost bleed** — every trade pays spread and commission; the cumulative cost of losing trades plus trading costs exceeds the income from winning trades
- **Overtrading** — placing trades without a genuine edge signal; frequency becomes an end in itself rather than a product of frequent valid setups
- **Single bad trade** — at small profit targets, one large loss (from a missed stop or bad fill) requires many winning trades to recover
- **Platform and latency dependence** — scalping requires direct market access, co-location, and ultra-low latency; standard retail platforms are not viable for scalping

## Composes Into
- **high-frequency** — scalping at algorithmic speed with co-located servers is high-frequency trading
- **market-making** — extreme scalping converges to market-making: providing liquidity at the inside quote
- **execution-system** — scalping requires an execution system optimized for speed and fill quality

## uncode.it Analog
**loop** — Scalping is the trading loop: execute the same operation (enter, capture small move, exit) repeatedly at high frequency, accumulating value through the repetition of a small, reliable edge. Just as a tight loop executes its body many times to accumulate a result that would be impossible in a single pass, scalping executes many small trades to accumulate a total P&L that would be impossible from a single large trade with the same edge per unit.
