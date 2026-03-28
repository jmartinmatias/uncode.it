---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: merge
---

# Buy — L1 Trading Primitive

## Primitive
Acquire a long position in an asset; add to position state in the long direction; profit if price subsequently rises.

## Role
Buy is the most fundamental positive act in trading. It converts capital and conviction into market exposure. When executed, it increases long position size, consumes capital or margin, and creates P&L sensitivity to upward price movement. Buy does not require the asset to already be held — it can initiate a new position or add to an existing one. The decision to buy encodes a directional thesis: that the asset will be worth more in the future than at the time of purchase.

## Properties
- **Direction** — establishes or increases long exposure; profit from price rises, loss from price declines
- **Capital consumption** — buy operations consume capital or margin; the amount is price × quantity
- **Basis establishment** — sets or adjusts the average cost basis of the position
- **Immediate execution** — at market: immediate fill at current ask; at limit: resting until price reaches limit
- **Partial fill risk** — large buy orders may only partially fill at the desired price; remainder requires resubmission or market order

## Behavior
```
Given: current position in asset X (may be zero, long, or short)
Apply: buy Q units at price P (market or limit)
Yield: position increased by Q units; cost basis adjusted; capital reduced by P × Q; long P&L sensitivity created
```

## Interactions
- **sell** — the inverse; sell reduces or reverses the position created by buy
- **execute** — the mechanism through which buy becomes a filled order
- **capital** — buy consumes capital; must verify available capital before buy
- **spread** — market buy orders cross the spread, paying the ask; limit buys rest below market
- **size** — determines how many units to buy given risk parameters

## Failure Modes
- **Buying into falling knife** — buying an asset in sharp decline without evidence of reversal; position immediately loses value
- **Overlapping buys** — multiple buy operations accumulating position beyond intended size
- **Capital neglect** — initiating a buy without verifying available capital; margin call or execution failure
- **Wrong instrument** — buying the wrong ticker due to symbol confusion; especially dangerous with similar symbols

## Composes Into
- **enter** — buy is typically the first operation in entering a new long position
- **scale** — repeated buys at different prices to average into a position
- **trade** — a complete round-trip starting with buy and ending with sell

## uncode.it Analog
**merge** — Buy is the merge primitive: it combines a new quantity into the existing position state, producing a new aggregate state. Just as merge combines two data structures into one with defined rules for conflict resolution, buy merges the new purchase into the existing position with a cost-basis-weighted averaging rule. The result is a new position state that aggregates all prior buys.
