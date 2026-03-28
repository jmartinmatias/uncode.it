---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: map
---

# Allocate — L1 Investing Primitive

## Primitive
Distribute available capital across assets according to a portfolio plan, applying the allocation function to each opportunity in the investable universe.

## Role
Allocation is the central act of portfolio management — the decision about where capital goes. It encompasses both the strategic allocation (what percentage of the portfolio belongs in each asset class, sector, or geography) and the tactical allocation (how much to each specific security). Allocation is not made security by security in isolation; it is a portfolio-level decision that must account for correlations, factor exposures, and total risk. The quality of allocation drives portfolio-level outcomes more than any single security selection.

## Properties
- **Portfolio-level scope** — allocation is evaluated for the total portfolio, not individual positions; a great allocation to a bad asset class is still bad allocation
- **Constraint enforcement** — allocation operates within capital constraints, risk budgets, and diversification requirements
- **Strategy expression** — the allocation map implements the investor's strategy; a value investor's allocation differs fundamentally from a growth investor's
- **Dynamic nature** — target allocations must be periodically refreshed as opportunities and valuations change
- **Irreversibility cost** — allocation decisions trigger tax events on rebalancing; allocation changes are not free

## Behavior
```
Given: available capital and a universe of investable assets with expected returns and risks
Apply: the allocation function that distributes capital according to conviction, risk, and strategy
Yield: a set of target position sizes that sum to total available capital, reflecting the portfolio plan
```

## Interactions
- **size** — allocation at the portfolio level; size at the position level; they interact
- **capital** — allocation distributes the available capital; sum of allocations must not exceed capital
- **portfolio-construction** — the pattern of which allocate is the central operation
- **diversification** — allocation must account for correlation; uncorrelated allocation achieves risk reduction
- **rebalance** — the operation that brings actual allocation back to target allocation over time

## Failure Modes
- **Security-level allocation blindness** — making great individual security picks but allocating too little to them to matter
- **Concentration by neglect** — letting winners run until they become dangerously large without deliberate choice
- **Benchmark hugging** — allocating closely to a benchmark index to avoid career risk; produces index returns at active fees
- **Paralysis** — spending so much time optimizing allocation that capital sits in cash; perfect allocation is worse than good allocation executed

## Composes Into
- **portfolio-construction** — the pattern of which allocation is the central operation
- **rebalance** — restores allocation to target when drift occurs
- **conviction-sizing** — allocates more capital to highest-conviction positions
- **portfolio-management** — ongoing system that includes allocation decisions

## uncode.it Analog
**map** — Allocate is `map` applied to the capital pool: it applies the allocation function to the set of investment opportunities, transforming each from "candidate asset" to "portfolio allocation." Like `map` that applies a function to each element of a collection, allocate applies the sizing/conviction function to each candidate asset to determine its portfolio weight.
