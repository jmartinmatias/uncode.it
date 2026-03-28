---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: reduce
---

# Expectancy — L4 Trading Primitive

## Primitive
Average profit per trade across a statistically significant sample; the arithmetic measure of edge: (win rate × average win) − (loss rate × average loss).

## Role
Expectancy is the bottom-line number that tells you whether your strategy is viable. A positive expectancy means that over a large enough sample, the strategy will produce net profit. A negative expectancy means that no amount of discipline or psychology can make the strategy work in the long run — the math is against it. Expectancy also reveals the shape of a strategy's edge: high win rate with small wins and small losses is a different beast than low win rate with large wins and small losses, even if they have identical expectancy.

## Properties
- **Formula** — E = (win rate × average win) − (loss rate × average loss); equivalently E = sum(all trade P&Ls) / number of trades
- **Sample size dependence** — expectancy is only meaningful over a large sample; 20 trades is insufficient for most strategies; 200+ trades begins to be statistically meaningful
- **Cost inclusion** — expectancy must be computed on net P&L after all transaction costs; gross expectancy is meaningless for viability assessment
- **Per-R expression** — expressing expectancy in "R" units (multiples of the stop distance) enables comparison across different instruments and position sizes
- **Regime sensitivity** — expectancy is not stable across regimes; a strategy may have positive expectancy in trending markets and negative expectancy in range-bound markets

## Behavior
```
Given: a trade log with N completed trades, each with realized P&L
Apply: compute win_rate = count(winning trades) / N
       compute avg_win = mean(P&L of winning trades)
       compute loss_rate = 1 - win_rate
       compute avg_loss = |mean(P&L of losing trades)|
       compute expectancy = (win_rate × avg_win) - (loss_rate × avg_loss)
Yield: expectancy per trade; if positive and statistically significant: strategy has demonstrated edge
```

## Interactions
- **edge** — positive expectancy is the evidence that edge exists; expectancy measures edge magnitude
- **trade** — each completed trade contributes one data point to the expectancy calculation
- **P&L** — expectancy is the average P&L per trade
- **trade-review** — systematic review produces the trade log from which expectancy is computed
- **position-management** — expectancy is affected by position management quality; consistent management produces more stable expectancy

## Failure Modes
- **Insufficient sample** — claiming positive expectancy from 15-20 trades; statistical noise produces positive results from random strategies over short samples
- **Gross vs. net** — computing expectancy on gross P&L and then applying costs as an afterthought; costs change the sign of expectancy for many strategies
- **Regime conflation** — pooling trades from different regimes into one expectancy number; hides that the strategy is negative expectancy in its current regime
- **Manipulation** — excluding losing trades from the sample to produce positive expectancy; data snooping within the trade history

## Composes Into
- **edge** — positive expectancy over a significant sample is the operational proof of edge
- **performance-attribution** — expectancy by strategy, time period, and market regime reveals what is and is not working
- **systematic** — systematic strategies can compute expectancy precisely from their historical trade log

## uncode.it Analog
**reduce** — Expectancy is reduce over the trade history: fold all trades into a running average using the mean function. Just as reduce takes a sequence of values and a combining function to produce a single accumulated value, expectancy takes the sequence of trade P&Ls and applies the mean function to produce a single number that summarizes the strategy's aggregate edge per unit of risk taken.
