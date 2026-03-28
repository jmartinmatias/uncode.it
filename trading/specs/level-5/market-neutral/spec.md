---
reviewed: 2026-03-28
level: L5
type: strategy
uncode_analog: cancel
---

# Market-Neutral — L5 Trading Primitive

## Primitive
Construct a portfolio with zero net market exposure; profit exclusively from the relative performance between long and short positions, independent of market direction.

## Role
Market-neutral is the hedge in hedge fund. By targeting zero market beta, the strategy's returns are theoretically uncorrelated with market direction — it should make money whether markets rise or fall, as long as the relative calls (longs outperform shorts) are correct. The strategy requires precise factor control: zero beta to the market, and ideally zero exposure to other systematic factors. Pure market-neutral alpha is rare and valuable; most strategies drift from true neutrality over time.

## Properties
- **Zero beta target** — the portfolio's sensitivity to market returns is zero or near-zero; achieved through equal dollar long and short or through beta-adjusted sizing
- **Factor neutrality extension** — strict market-neutral strategies extend neutrality beyond market beta to sector, style, and other factor exposures
- **Alpha purity** — returns should reflect only the relative performance of individual asset selection, uncontaminated by factor exposures
- **Volatility reduction** — low beta to market should produce lower volatility than directional strategies, with better Sharpe ratio
- **Constant construction** — neutrality must be maintained continuously as prices move; positions need regular rebalancing

## Behavior
```
Given: a universe of assets with signals for expected relative performance
Apply: construct portfolio where sum(long beta) = sum(short beta); net beta = 0
       continuously monitor and rebalance to maintain neutrality as prices evolve
Yield: returns driven purely by relative performance of long vs. short selections
       — P&L uncorrelated with market direction if neutrality is maintained
```

## Interactions
- **long-short** — market-neutral is long-short at zero net beta; more constrained
- **hedge** — the short book specifically sized to hedge the market exposure of the long book
- **portfolio** — portfolio construction is the key challenge; optimization required for factor neutrality
- **pairs-trading** — pairs-trading achieves market-neutrality naturally through the paired structure

## Failure Modes
- **Beta drift** — as prices move, the portfolio's beta changes; if not rebalanced, neutrality is lost
- **Factor exposure concentration** — market-neutral on beta but concentrated in sector or style; "neutral" portfolio has a large sector bet
- **Crisis correlation** — market-neutral strategies often become market-correlated in crises; risk-off triggers simultaneous selling of longs and buying of shorts
- **Leverage hidden in neutrality** — large gross exposure (200% long, 200% short) appears neutral on net but carries substantial leverage risk

## Composes Into
- **statistical-arbitrage** — stat arb is market-neutral by construction
- **pairs-trading** — each pair is naturally market-neutral
- **long-short** — market-neutral is a specific, constrained version of long-short

## uncode.it Analog
**cancel** — Market-neutral is the cancel pattern applied to market exposure: the long book and short book are sized and chosen to cancel out market beta, leaving only the idiosyncratic component. Just as cancel removes a pending operation from the queue, market-neutral construction removes market direction from the portfolio's risk profile, leaving only the relative-performance exposure that the manager is specifically trying to express.
