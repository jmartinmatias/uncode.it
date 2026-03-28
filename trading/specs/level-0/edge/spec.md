---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: constant
---

# Edge — L0 Trading Primitive

## Primitive
The systematic advantage that makes a trading strategy positive-expectancy over a statistically significant sample; the invariant reason the strategy should work.

## Role
Edge is the entire justification for trading. Without edge — a reason why outcomes should be better than random after all costs — trading is a negative-expectancy activity (because costs are certain while gains are not). Edge does not guarantee profits on any individual trade; it guarantees positive expectancy over large samples. Edge can be informational (better data), analytical (better models), behavioral (better discipline), or structural (better execution). The critical discipline is identifying edge before entering markets, not after winning.

## Properties
- **Positive expectancy** — the mathematical core: (win rate × avg win) - (loss rate × avg loss) > 0 after all costs
- **Specificity** — edge is always edge in a specific market, at a specific time horizon, over a specific strategy; general claims of edge are meaningless
- **Decay** — edge erodes as more capital discovers it and prices it in; all edges have a half-life
- **Falsifiability** — a claimed edge must be falsifiable by live trading; if no outcome would cause the claim of edge to be abandoned, it is not edge but belief
- **Durability** — structural edge (derived from market structure, participant incentives, or regulatory advantage) is more durable than statistical edge (derived from data patterns alone)

## Behavior
```
Given: a defined strategy with explicit entry, exit, and sizing rules
Apply: execute the strategy over a statistically significant number of trades in live markets
Yield: if expectancy > 0 after all costs over sufficient sample: edge confirmed (provisionally)
       if expectancy ≤ 0: no edge; strategy should not be traded at risk
```

## Interactions
- **signal** — signal is the source of edge; edge is signal converted into consistent positive expectancy
- **capital** — edge compounds capital; without edge, capital erodes through costs
- **thesis** — a thesis is the statement of edge in a specific trade; why this trade has positive expectancy now
- **expectancy** — the quantitative measure of edge: average profit per trade across the strategy's history
- **market-efficiency** — the meta-level question: does edge exist, and in what form?

## Failure Modes
- **Survivorship illusion** — confusing a lucky run with genuine edge; all random strategies have periods of positive expectancy
- **Backtest edge without live edge** — edge that survives backtesting but disappears in live trading due to market impact, overfitting, or regime change
- **Edge attribution error** — attributing results to the wrong edge; winning due to market beta (rising tide) rather than genuine alpha
- **Edge decay blindness** — continuing to trade an edge long after it has been arbitraged away; fighting diminishing returns without acknowledging they are terminal

## Composes Into
- **expectancy** — the quantitative measure of edge per trade
- **systematic** — a strategy type built around making edge explicit and rule-based
- **edge-or-exit** — the philosophy that trading without edge is irrational
- **research-pipeline** — the process for identifying, validating, and maintaining edge

## uncode.it Analog
**constant** — Edge is the constant primitive: the invariant reason the strategy should work that underlies every trade. Just as a constant does not change between function calls and provides the stable basis for computation, edge is the stable property of the strategy that must be present for every trade to have positive expectancy. When the constant changes (edge decays), the entire computation (strategy) is invalidated and must be rebuilt.
