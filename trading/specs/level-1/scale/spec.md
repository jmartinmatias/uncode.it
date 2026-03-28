---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: map
---

# Scale — L1 Trading Primitive

## Primitive
Add to or reduce a position in increments at multiple price levels rather than transacting the full intended size at once; manage market impact and average price.

## Role
Scaling is the tool for managing the tension between conviction and uncertainty. Scaling in allows the trader to begin capturing a move before the full thesis is confirmed, then add more as confirmation accumulates. Scaling out allows partial profit-taking while maintaining exposure to further upside. Scaling also manages market impact: a large position cannot be accumulated or liquidated at a single price without moving the market against itself; spreading execution across time and price levels reduces that impact.

## Properties
- **Tranching** — position is accumulated or reduced in defined tranches at different price levels
- **Average improvement** — scaling into a falling asset reduces average cost; scaling into a rising asset increases average entry (but confirms the thesis)
- **Risk management** — initial small position reduces risk before thesis is confirmed; full size only at maximum confirmation
- **Market impact reduction** — spreading a large order over time prevents a single large market impact event
- **Plan requirement** — scaling requires a pre-defined plan: how many tranches, at what prices, triggered by what conditions

## Behavior
```
Given: a trading thesis with defined entry zone, target size, and confirmation criteria
Apply: enter initial tranche (e.g., 1/3 of target) at first entry signal
       add second tranche when confirmation occurs (price moves favorably or secondary signal fires)
       add third tranche at maximum confirmation
Yield: full position built at an average entry price; each tranche added only when risk is justified
```

## Interactions
- **size** — total target size is determined first; scaling divides that total into tranches
- **enter** — each scale-in is an enter operation for the tranche
- **exit** — scaling out applies the same logic to exits: partial exits at defined levels
- **market-impact** — scaling over time reduces market impact compared to a single large order
- **average-down trap** — scaling into a falling price (adding to losers) is different from scaling in on confirmation; the former is a failure mode, the latter is a tool

## Failure Modes
- **Average-down confusion** — adding to losing positions as if it were scaling; every scale-in must be based on fresh confirmation, not on reducing cost basis
- **Tranche-size inconsistency** — adding larger tranches as price moves adversely; increasing exposure at the moment of maximum uncertainty
- **Over-scaling** — so many tranches that the position becomes unwieldy to track and manage
- **No exit scale plan** — scaling in without a corresponding plan for scaling out; the exit becomes improvised and emotional

## Composes Into
- **position-management** — scaling is a core position management tool
- **trade** — scaling modifies how entry and exit are executed within a trade
- **execution-system** — scaling algorithms automate the tranche execution process

## uncode.it Analog
**map** — Scale is the map primitive applied to position size over time: it applies the same entry or exit operation to a sequence of price levels or confirmation events, transforming the full intended position incrementally. Just as map transforms each element of a collection with the same function, scale applies the same sizing logic to each tranche, producing the final full position as the accumulated result of the mapped operations.
