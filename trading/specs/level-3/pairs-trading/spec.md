---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: diff
---

# Pairs-Trading — L3 Trading Primitive

## Primitive
Go long one asset and short a correlated asset simultaneously; profit from convergence of the spread when it deviates from its historical mean.

## Role
Pairs-trading is the purest form of relative-value trading. By holding a long and a short in correlated assets, the strategy eliminates most market exposure and trades the relationship between the two rather than their absolute direction. The edge comes from mean-reversion of the spread: when the spread between two correlated assets widens beyond its historical norm, the strategy bets it will narrow. The critical requirement is that the correlation is structural (two companies in the same industry with shared fundamentals), not coincidental.

## Properties
- **Structural correlation** — the pair must share a common fundamental driver that makes their prices move together; purely statistical correlation is not sufficient
- **Spread stationarity** — the spread between the pair must be mean-reverting (stationary) for the strategy to work; cointegration tests validate this
- **Hedge ratio** — the size of the long and short positions must be calibrated so that the position is approximately market-neutral; the hedge ratio is not necessarily 1:1
- **Entry/exit thresholds** — entry when spread exceeds 2 standard deviations from mean; exit at mean reversion; stop if spread extends beyond 3 standard deviations
- **Pair-specific capacity** — pair trades have limited capacity; large positions move the spread themselves

## Behavior
```
Given: two assets A and B with structural correlation and stationary spread S = price(A) - hedge_ratio × price(B)
Apply: compute z-score = (S - mean(S)) / std(S)
       if z-score > 2: sell A, buy B (spread expected to narrow)
       if z-score < -2: buy A, sell B (spread expected to narrow)
       exit when z-score returns to 0 (spread at mean); stop when z-score exceeds ±3
Yield: profit from spread convergence; market exposure approximately hedged by long-short structure
```

## Interactions
- **mean-reversion** — pairs-trading is mean-reversion applied to a spread rather than an absolute price
- **hedge** — the short leg hedges the market exposure of the long leg
- **correlation** — the strategy is only valid while the assets remain structurally correlated; correlation breakdown is the primary risk
- **arbitrage** — pairs-trading is a soft form of arbitrage: related but not equivalent assets

## Failure Modes
- **Correlation breakdown** — the pair decouples permanently; one asset moves due to a specific event that does not affect the other; the spread doesn't revert
- **Regulatory or M&A disruption** — one company is acquired or faces idiosyncratic event; spread moves permanently, not temporarily
- **Spread extends further** — after entry at z-score = 2, spread widens to z-score = 4, 5, 6; if no stop, position accumulates unlimited loss
- **Overfitting the pair** — selecting a pair based solely on historical correlation that has no fundamental basis; correlation was spurious

## Composes Into
- **statistical-arbitrage** — pairs-trading at scale with many pairs simultaneously
- **market-neutral** — pairs-trading targets zero market exposure by design
- **long-short** — pairs-trading is the specific, hedged form of long-short

## uncode.it Analog
**diff** — Pairs-trading is the diff primitive: it computes and trades the difference between two related values (the spread), betting that this difference will return to its baseline. Just as diff compares two states and produces the delta between them, pairs-trading tracks the delta between two asset prices and trades when that delta deviates significantly from its historical baseline.
