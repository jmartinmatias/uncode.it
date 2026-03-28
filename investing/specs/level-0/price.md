---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: tap
---

# Price — L0 Investing Primitive

## Primitive
The current market exchange rate for an asset; an observable signal that reflects collective supply and demand at a moment in time, which may differ materially from intrinsic value.

## Role
Price is the investor's input, not their goal. Where the trader optimizes around price movement, the investor uses price as a signal of opportunity — a low price relative to value creates the margin of safety that makes an investment attractive. Price is always knowable (for liquid markets); value must be estimated. This asymmetry between the knowable and the estimable is the core tension of fundamental investing.

## Properties
- **Observability** — price is always visible in liquid markets; unlike value, it requires no estimation
- **Volatility** — prices fluctuate constantly based on flows, sentiment, news, and liquidity conditions
- **Non-equivalence to value** — price and value can diverge substantially and persist in divergence for extended periods
- **Mean-reversion tendency** — over long horizons, price tends to converge toward value, though the timeline is uncertain
- **Information content** — price encodes the aggregated beliefs of all market participants; ignoring it entirely is as dangerous as trusting it completely
- **Anchoring hazard** — investors systematically anchor to prices paid or prices seen; price is not a reference point for value

## Behavior
```
Given: a liquid market for an asset at a point in time
Apply: the aggregation of all buy and sell orders from all market participants
Yield: a single observable price that clears the market, reflecting supply/demand at that moment
```

## Interactions
- **value** — price oscillates around value over time; the gap between them is the investor's opportunity
- **margin-of-safety** — created when price is sufficiently below value
- **yield** — calculated as income divided by price; falls as price rises
- **buy/sell** — operations that execute at current price
- **comparable-analysis** — uses prices of similar assets to infer value

## Failure Modes
- **Price anchoring** — treating the price paid as a reference point for future decisions; sunk cost fallacy
- **Price-value conflation** — assuming a falling price means the asset is getting cheaper (it may, or the value may be falling too)
- **Price as validation** — treating rising price as confirmation of thesis quality rather than examining fundamentals
- **Precision illusion** — the exactness of price creates false confidence in knowability; value remains uncertain even when price is precise

## Composes Into
- **valuation** — compared against estimated value to determine attractiveness
- **margin-of-safety** — the gap between price and estimated value
- **return** — change in price over the holding period, plus income received
- **yield** — income expressed as a fraction of price

## uncode.it Analog
**tap** — Price is a tap on the market's current output: an observable signal at a point in time. Like `tap`, it reads the current state without modifying it, but unlike a `constant`, price changes with every transaction. The key insight is that tapping price does not give you value — it gives you market sentiment at that moment.
