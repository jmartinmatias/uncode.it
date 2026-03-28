---
reviewed: 2026-03-28
level: L5
type: strategy
uncode_analog: accumulate
---

# Long-Only — L5 Trading Primitive

## Primitive
Buy and hold positions without shorting; profit only from price appreciation; the simplest and most widely practiced trading strategy structure.

## Role
Long-only is the baseline of all investing. No short positions are held; losses occur when owned assets decline; profits occur when they rise. Long-only carries full market beta — when markets fall, long-only portfolios fall with them. The strategy's edge must come from asset selection (owning assets that rise more than the market) rather than from market-direction bets. Long-only is simple, liquid, and the default mode of most institutional capital. Its primary limitation is that it cannot profit from declining markets.

## Properties
- **Full long beta** — the portfolio moves with the market; in bear markets, long-only portfolios suffer unless defensive positioning is exceptional
- **No short exposure** — eliminates short-squeeze risk, borrow costs, and the complexity of managing short positions
- **Liquidity advantage** — most long-only strategies can be scaled to very large sizes without liquidity issues (unlike short books)
- **Benchmark-relative evaluation** — long-only managers are typically evaluated versus a market benchmark; the question is not absolute return but alpha relative to the index
- **Concentrated vs. diversified** — long-only can range from a single concentrated position to a diversified portfolio approaching index weights

## Behavior
```
Given: a set of investable assets and a defined selection process
Apply: buy assets that are expected to outperform; hold until thesis resolves or target is reached
       never short; cash position is the only hedge against market declines
Yield: portfolio of long positions generating P&L that reflects asset selection quality and market direction
```

## Interactions
- **alpha** — long-only generates alpha through stock selection; the benchmark does the heavy lifting
- **position** — long-only positions are exclusively positive (long) across all instruments
- **hedge** — long-only strategies use cash or options as hedges; cannot short assets as a hedge
- **benchmark** — long-only performance is measured relative to a benchmark index

## Failure Modes
- **Bear market blindness** — no mechanism to profit or protect from declining markets; full downside participation
- **Benchmark hugging** — staying close to benchmark weights to minimize career risk; generates no alpha but also no underperformance
- **Concentration risk** — concentrated long-only portfolios have high idiosyncratic risk without the diversification benefit of a short book
- **Cash timing failure** — using cash as the hedge: market timing of cash allocation is systematically unsuccessful

## Composes Into
- **portfolio** — long-only strategy produces a portfolio of long positions
- **passive-rise** — the logical endpoint of long-only: owning the index passively
- **fundamental research** — long-only strategies typically rely on fundamental analysis for asset selection

## uncode.it Analog
**accumulate** — Long-only is the accumulate pattern: positions are added over time and held, with the portfolio growing through time and gains. Just as accumulate builds a running total by adding positive values, long-only builds a portfolio by adding long positions, relying on the accumulated appreciation of held assets to generate returns. No subtraction (shorting) is permitted; only addition and waiting.
