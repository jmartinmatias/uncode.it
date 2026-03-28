---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: guard
---

# Entry-Criteria — L4 Trading Primitive

## Primitive
The complete set of conditions that must all be satisfied before a position is initiated; the AND-gate that converts setup recognition into a specific trade action.

## Role
Entry criteria are the final filter between observation and commitment. Where a setup says "this looks interesting," entry criteria say "yes, now, at this price, with this stop, at this size." They are more specific than a setup and more operational: they define not just that a trade should happen, but exactly how it should happen. Rigorous entry criteria prevent chasing (entering too late), premature entry (entering before confirmation), and arbitrary entry (entering without a defined reason).

## Properties
- **Completeness** — entry criteria specify all parameters: direction, instrument, price, size, stop, and target
- **AND conjunction** — all criteria must be satisfied simultaneously; a partial satisfaction is not entry
- **Pre-specification** — criteria are defined before the trade, not after; defining criteria while watching the market invites rationalization
- **Objective testability** — each criterion is objectively testable; a discretionary criterion that depends on "feel" is not a criterion but a judgment
- **Time-of-day and context awareness** — entry criteria include market context conditions: volume must be at X level, market must be in Y regime

## Behavior
```
Given: a confirmed setup and a candidate trade with defined parameters
Apply: evaluate each entry criterion: price at or better than entry level? volume confirming? market in appropriate session? risk budget available?
       if ALL criteria met simultaneously: initiate entry at defined price with defined stop and size
       if ANY criterion not met: no entry; resume observing
Yield: trade initiated with all parameters defined — or trade declined with specific criterion cited as blocker
```

## Interactions
- **setup** — setup is the prerequisite; entry criteria are evaluated only after setup is confirmed
- **size** — position size is part of the entry criteria; undefined size means no valid entry
- **stop** — stop price is defined as part of entry criteria; entering without a stop violates the criteria
- **thesis** — entry criteria are the operational expression of the thesis conditions
- **risk-management** — risk budget availability is an entry criterion; no risk budget = no entry

## Failure Modes
- **Criteria erosion** — lowering the bar on individual criteria because the trader wants to be in the trade; criteria become flexible
- **Missing criteria** — entering without specifying all parameters; size, stop, or target left undefined
- **Context-free entry** — satisfying technical entry criteria without checking whether the broader market context supports the trade
- **Simultaneous-criteria confusion** — treating criteria as alternative (OR) rather than conjunctive (AND); entering when only some are met

## Composes Into
- **trade** — satisfied entry criteria trigger the trade initiation
- **trade-review** — entry criteria are evaluated in post-trade review: were they actually satisfied at entry?
- **trading-system** — entry criteria are the entry logic of a complete trading system

## uncode.it Analog
**guard** — Entry criteria are the guard with AND-conjunction: every condition in the set must be true simultaneously before the body (trade entry) executes. Just as a complex guard evaluates multiple predicates with logical AND, entry criteria require all conditions — setup confirmed, price at level, volume confirming, risk budget available, stop defined — to be simultaneously true. A single false condition blocks the entire entry.
