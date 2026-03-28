---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: result
---

# Exit-Criteria — L4 Trading Primitive

## Primitive
The specific conditions under which a trade is closed — target reached, stop triggered, or thesis broken — defined before entry and executed mechanically when met.

## Role
Exit criteria determine when a trade is over. They are the complement to entry criteria: where entry criteria define when to start, exit criteria define when to stop. The three canonical exit conditions form a complete and mutually exclusive set: the target is reached (planned success), the stop is hit (planned failure), or the thesis breaks (unplanned invalidation). All three must be defined before entry. Trading without defined exit criteria is holding without a plan — and holding without a plan produces emotional decisions at the worst possible moments.

## Properties
- **Three-part completeness** — every trade should have all three exit conditions defined: profit target, stop loss, and thesis-break condition
- **Pre-specification** — exit criteria are defined at entry, not as the trade develops; post-entry criteria definition is rationalization
- **Mechanical execution** — exit criteria are executed when triggered, not debated; the time for debate is before entry
- **Priority order** — stop and thesis-break exit immediately (risk limiting); target exit may use limit orders to optimize price
- **Non-negotiability of stop** — the stop exit criterion cannot be modified adversely after entry; moving the stop is a decision to accept more loss, not a criteria modification

## Behavior
```
Given: an open trade with defined stop S, target T, and thesis-break conditions B
Apply: monitor continuously
       if price reaches S: exit immediately at market (stop triggered)
       if price reaches T: exit at limit or market (target reached)
       if thesis-break conditions B are met: exit immediately regardless of price (thesis invalid)
Yield: position closed; realized P&L recorded; trade record complete
```

## Interactions
- **stop** — stop is the price-level exit criterion; the automatic downside limit
- **thesis-break** — thesis invalidation is the condition-based exit criterion; may trigger at any P&L level
- **thesis** — exit criteria are derived from the thesis: what would confirm it, what would invalidate it
- **trade-review** — review evaluates whether exit criteria were followed; whether the criteria themselves were appropriate
- **P&L** — realized P&L is determined by which exit criterion triggered

## Failure Modes
- **Criteria modification under pressure** — moving the stop to avoid realizing a loss; changing the target to collect a smaller profit when more seemed close
- **Partial criteria** — defining stop and target but not thesis-break; or defining only stop with no target
- **Override tendency** — having defined criteria but consistently overriding them based on in-the-moment reasoning; criteria become suggestions rather than rules
- **Target greed** — raising the target as price approaches it ("it could go higher"); the trade runs past its thesis

## Composes Into
- **trade** — exit criteria complete the trade definition started by entry criteria
- **trade-review** — exit criteria are the benchmark against which actual exit is reviewed
- **risk-management** — stop is the risk-management component of exit criteria

## uncode.it Analog
**result** — Exit criteria define when to evaluate the result: the trade's result is determined when the exit condition fires. Just as result is produced when a computation reaches its terminal condition (success or failure), exit criteria define the terminal conditions for a trade and determine whether the result is Ok(profit) or Err(loss). The trade has no result until one of the exit criteria is triggered.
