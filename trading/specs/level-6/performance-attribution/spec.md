---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: diff
---

# Performance-Attribution — L6 Trading Primitive

## Primitive
The decomposition of portfolio returns by source — factor, strategy, time period, and trader — to identify what is generating returns, what is not, and why.

## Role
Performance attribution answers the hardest question in trading: where did these returns come from? Without attribution, positive returns are attributed to skill when they may be beta; negative returns are attributed to bad luck when they may be bad process. Attribution decomposes the portfolio's total return into components: how much came from market exposure, how much from sector selection, how much from stock selection, how much from timing, and how much from transaction costs. Accurate attribution enables the manager to double down on genuine alpha sources and eliminate non-alpha-generating costs.

## Properties
- **Factor decomposition** — total return is decomposed into contributions from systematic factors (market, sector, value, momentum) plus residual (alpha)
- **Attribution by strategy** — in a multi-strategy book, each strategy's contribution to total P&L is measured separately
- **Attribution by time** — returns are decomposed by period to identify when value is created vs. destroyed
- **Transaction cost attribution** — slippage, commissions, and financing costs are attributed separately; they may be eroding more alpha than realized
- **Risk-adjusted attribution** — attribution must account for the risk taken; a high-return strategy that took excessive risk may have inferior risk-adjusted contribution

## Behavior
```
Given: complete portfolio history with positions, trades, market prices, and factor returns
Apply: regress portfolio returns against factor returns to decompose contribution
       compute strategy-by-strategy P&L contribution from trade records
       aggregate transaction costs and financing costs separately
Yield: attribution report: factor return contribution (free) + alpha contribution (skill) + cost drag (friction)
       — by strategy, by time period, by security, by factor
```

## Interactions
- **alpha** — attribution identifies the alpha component of returns; it separates skill from beta and luck
- **P&L** — attribution decomposes P&L into its sources
- **trade-review** — trade-level review is the micro-level version of attribution; attribution aggregates many trade reviews
- **research-pipeline** — attribution data feeds back into the research pipeline; what's working informs what to research next

## Failure Modes
- **Factor model incompleteness** — using an incomplete factor model; genuine alpha is attributed to unexplained factors rather than skill
- **Attribution gaming** — constructing attribution frameworks that systematically attribute returns to skill; garbage in, garbage out
- **Survivorship in attribution** — only attributing strategies that are still running; strategies that failed and were shut down are excluded from the record
- **Cost attribution neglect** — not fully accounting for all costs; stated alpha is higher than actual alpha net of all friction

## Composes Into
- **research-pipeline** — attribution data feeds research; good attribution identifies where to invest in research
- **systematic** — systematic strategies produce the clean records that enable precise attribution
- **edge-or-exit** — attribution is how you determine whether a strategy has edge in its current form

## uncode.it Analog
**diff** — Performance attribution is the diff of expected vs. actual returns: it computes the difference between what the portfolio would have returned from passive factor exposure and what it actually returned, identifying each source of divergence. Just as diff decomposes the difference between two states into specific changes, attribution decomposes the difference between benchmark return and portfolio return into specific sources of alpha generation and alpha erosion.
