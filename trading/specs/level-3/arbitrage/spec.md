---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: race
---

# Arbitrage — L3 Trading Primitive

## Primitive
Simultaneously buy and sell equivalent assets at different prices; capture the price difference as risk-free (or near-risk-free) profit.

## Role
Pure arbitrage is the closest thing to free money in markets — and it is vanishingly rare and nearly instantly competed away. Practical arbitrage involves simultaneously transacting in two related instruments whose prices are temporarily out of alignment, locking in a spread before the prices converge. The word "simultaneously" is critical: the arbitrage is risk-free only if both legs execute at the intended prices. In practice, execution risk, transaction costs, and convergence uncertainty make most "arbitrage" a risk-reduced trade rather than a risk-free one.

## Properties
- **Near-simultaneity requirement** — both legs must execute near-simultaneously; the gap between legs creates execution risk
- **Convergence assumption** — the prices must converge; most arbitrage relationships are structural (futures-spot parity, ETF-NAV) but convergence can be delayed or fail
- **Capital intensity** — arbitrage opportunities are typically small per unit; large capital is required to make the absolute return significant
- **Speed advantage requirement** — as arbitrage is discovered and competed for, the edge moves to whoever can execute faster
- **Zero-sum at limit** — pure arbitrage opportunities disappear as capital competes for them; the arbitrage itself causes convergence

## Behavior
```
Given: two equivalent assets A and B where price(A) ≠ price(B) and arbitrage relationship holds
Apply: simultaneously buy the cheaper (A) and sell the more expensive (B)
       hold until prices converge; exit both legs
Yield: profit = initial price difference - transaction costs (both legs) - carry costs (if held overnight)
       — risk: execution failure on one leg; convergence failure; transaction costs exceed spread
```

## Interactions
- **execute** — simultaneous execution is the critical requirement; leg risk grows with execution gap
- **spread** — arbitrage profit = price difference - (2 × spread + commissions); must be positive
- **risk** — pure arbitrage is zero-risk; in practice, leg risk and convergence risk make it low-risk, not zero-risk
- **pairs-trading** — pairs-trading is a softer form of arbitrage: related but not equivalent assets

## Failure Modes
- **Execution failure** — one leg fills; the other doesn't; the trader is now directionally exposed
- **Convergence failure** — the price relationship breaks down rather than converging; "relative value arbitrage" is not risk-free
- **Transaction cost miscalculation** — spreads and commissions consume the entire arbitrage spread; positive paper opportunity is negative after costs
- **Leverage-induced fragility** — arbitrage opportunities are small per unit; high leverage to amplify returns creates fragility if convergence is delayed (LTCM)

## Composes Into
- **statistical-arbitrage** — systematic, quantitative extension of the arbitrage principle to baskets of assets
- **market-neutral** — arbitrage strategies have zero market exposure by design
- **execution-system** — fast, simultaneous execution is the competitive advantage in arbitrage

## uncode.it Analog
**race** — Arbitrage is the race primitive: it initiates two concurrent operations (buy the cheap leg, sell the dear leg) that must complete together before the opportunity closes. Just as race runs multiple concurrent computations and captures the first successful result, arbitrage races to capture the price difference before other participants close it. The arbitrageur must complete both legs before the market corrects the mispricing.
