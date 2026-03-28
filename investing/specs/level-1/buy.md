---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: merge
---

# Buy — L1 Investing Primitive

## Primitive
Acquire an asset by exchanging capital; initiates a new position or adds to an existing one at current market price.

## Role
Buy is the initiating operation of investing: it is the moment capital is put to work. Unlike trading, where the buy is often triggered by a technical signal or momentum observation, the investing buy is triggered by the completion of an analytical process — thesis formation, valuation, margin of safety assessment, position sizing. The investor buys when price is sufficiently below value. The operation itself is simple; the work that precedes it is everything.

## Properties
- **Thesis dependency** — a buy without a written thesis is speculation; the thesis must precede the transaction
- **Price at execution** — the buy executes at the current market price; limit orders allow price targeting but may not execute
- **Cost basis establishment** — buy sets the cost basis against which future returns are measured and taxes are calculated
- **Timing ambiguity** — the right time to buy is when the thesis is valid and price is below value; market timing beyond this is not reliably possible
- **Opportunity cost** — buying one asset means not buying another; every buy is a comparison

## Behavior
```
Given: an asset with a valid thesis, an estimated value above current price, and available capital
Apply: exchange capital for asset at market price, establishing a position
Yield: a position in the asset at a defined cost basis, with the thesis and target value documented
```

## Interactions
- **thesis** — must exist before buy executes; buy without thesis is speculation
- **margin-of-safety** — buy should only occur when margin of safety is adequate
- **size** — determines how much capital the buy deploys
- **capital** — buy depletes available capital; must be managed against total portfolio
- **position** — buy creates or enlarges a position

## Failure Modes
- **Buying without a thesis** — purchasing because of price momentum, friend's recommendation, or news; no basis for the hold/exit decision
- **Insufficient margin of safety** — buying too close to estimated value; any estimation error produces a loss
- **Averaging into a deteriorating thesis** — buying more as price falls when the thesis is breaking, not just price declining
- **FOMO buying** — purchasing after significant appreciation because the price signal feels like validation of quality

## Composes Into
- **dollar-cost-averaging** — systematic buy operation on a fixed schedule
- **portfolio-construction** — the deliberate assembly of buys across assets
- **investment-thesis** — the pattern that must precede and constrain buy
- **position** — the structure that buy creates

## uncode.it Analog
**merge** — Buy is `merge` applied to the portfolio state: a new asset is combined with the existing collection, producing an updated state that includes the new holding. Like `merge`, buy requires that the two things being combined are compatible (asset fits portfolio thesis and risk parameters) and produces a new combined state (portfolio + new position).
