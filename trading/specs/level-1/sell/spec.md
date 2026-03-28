---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: filter
---

# Sell — L1 Trading Primitive

## Primitive
Reduce or eliminate a long position, or establish a short position; profit if price subsequently falls.

## Role
Sell is the exit and the short initiation. For a long position, selling realizes P&L — it converts unrealized paper gains or losses into real outcomes. For a flat or short position, selling establishes negative exposure: the obligation to return borrowed shares. Selling requires either owning the asset (long exit) or borrowing it (short initiation). The decision to sell encodes a directional view (price will fall) or risk management (the long position must be reduced). Selling a position is emotionally harder than holding through losses, which is why most trading losses are larger than they need to be.

## Properties
- **Direction** — reduces long exposure or establishes short exposure
- **Realization** — selling a long position converts unrealized P&L to realized P&L; the trade is now in the books
- **Borrowing requirement** — short selling requires borrowing shares, which has a cost (borrow fee) and can be recalled
- **Capital release** — selling a long position releases capital for redeployment
- **Tax event** — in most jurisdictions, selling a long position is a taxable event; short-term vs. long-term treatment differs

## Behavior
```
Given: a current position in asset X (long, short, or flat)
Apply: sell Q units at price P (market or limit)
Yield: if long: position reduced by Q; P&L realized for exited portion; capital returned
       if flat: short position of Q established; capital posted as margin; short P&L sensitivity created
```

## Interactions
- **buy** — the inverse; buy reduces or reverses the position created by short sell
- **stop** — often implemented as a sell order that triggers automatically at a defined price
- **exit** — sell is the execution mechanism for exit decisions
- **borrow** — short selling requires a borrow; borrow availability and cost constrain short selling
- **P&L** — realized P&L is computed at the moment of sell for the exited long portion

## Failure Modes
- **Capitulation** — selling at the bottom due to pain; the worst time to sell a long or cover a short
- **Short squeeze risk** — short positions can be forced to cover at any price if the broker recalls shares or the price rises sharply
- **Partial exit confusion** — selling partial position without updating risk calculations for the remaining long
- **Tax year blindness** — selling without considering tax consequences; a sale that moves P&L from long-term to short-term rates may be suboptimal

## Composes Into
- **exit** — sell is the mechanism that implements an exit decision
- **stop** — a conditional sell that triggers at a defined adverse price
- **scale** — repeated sells at different prices to exit a position over time
- **trade** — a complete round-trip ending with sell

## uncode.it Analog
**filter** — Sell is the filter primitive: it removes elements from the position state according to a condition (price target met, stop triggered, thesis broken). Just as filter passes through elements that match a predicate and removes those that do not, sell removes exposure from the position state when the condition for exit is satisfied. The remainder is the surviving position.
