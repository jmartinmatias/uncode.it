---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: compare
---

# Price — L0 Trading Primitive

## Primitive
The current market-agreed exchange rate for an asset; always relative to time, counterparty, and quantity traded.

## Role
Price is the primary output of every market and the primary input to every trading decision. It encodes the aggregated beliefs of all market participants about the present value of a future claim. Price is not a fact about the world — it is a fact about the current balance of buyers and sellers, which changes continuously as information arrives and participants update their beliefs. Every other trading primitive is either derived from price or acts upon price.

## Properties
- **Relativity** — price is always relative: to a currency, to a time, to a counterparty, and to the quantity traded (price for 100 shares differs from price for 100,000 shares)
- **Temporality** — every price observation is timestamped; a price without a time is meaningless
- **Bid-ask duality** — at any moment there are two prices: the price at which the market will sell to you (ask) and the price at which the market will buy from you (bid)
- **Continuity** — in liquid markets, price changes are frequent and small; in illiquid markets, price gaps are common
- **Reflexivity** — the act of trading at a price changes the price, which changes future trading behavior

## Behavior
```
Given: a market with at least one buyer and one seller with different valuations
Apply: continuous matching of buy and sell orders at agreed prices
Yield: a sequence of price observations over time that encode the market's current valuation consensus
```

## Interactions
- **volume** — price moves are more informative when accompanied by high volume; price moves on low volume may reverse
- **spread** — the gap between bid and ask prices; the cost of transacting immediately
- **liquidity** — thin liquidity means large trades move price significantly; deep liquidity absorbs trades with minimal impact
- **volatility** — the statistical distribution of price changes over time; high volatility means price is highly uncertain
- **signal** — price patterns and levels can constitute signals if they have predictive value for future price

## Failure Modes
- **Staleness** — using a price observation that is too old to reflect current market conditions; in fast markets, seconds-old data is stale
- **Wrong reference** — comparing prices without accounting for different counterparties, quantities, or timestamps
- **Illusion of precision** — treating a quoted price as the price at which you can actually transact, ignoring spread and market impact
- **Price anchoring** — making decisions based on a prior price level that is no longer relevant to current market conditions

## Composes Into
- **spread** — the difference between two simultaneous prices (bid and ask)
- **P&L** — the difference between entry price and exit price times position size
- **signal** — price patterns and levels with predictive value
- **thesis** — a belief about where price will go and why

## uncode.it Analog
**compare** — Price is the compare primitive of trading: it always expresses a relationship (this for that, now, in this quantity) rather than an absolute value. Just as compare has no meaning without two operands, price has no meaning without a reference: a currency, a counterparty, a time. A price is always a ratio, never a standalone fact.
