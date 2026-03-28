---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: compose
---

# Trade — L2 Trading Primitive

## Primitive
A complete round-trip: thesis → entry → position management → exit; the atomic unit of trading activity with defined beginning, middle, and end.

## Role
A trade is the complete unit of analysis in trading. Not an order, not a fill, not a position state — but the full lifecycle from committing to a thesis through managing the resulting position to resolving it with an exit. Trades are the atoms of performance: win rate, average win, average loss, expectancy — all statistics that characterize a strategy — are computed over trades. Every trade has a complete record: why it was taken, how it was managed, what happened, and what it revealed.

## Properties
- **Completeness** — a trade is only complete when the position is fully exited; open trades have undefined outcomes
- **Thesis-bound** — each trade is linked to a specific thesis; the trade is fully resolved when the thesis is confirmed or falsified
- **P&L definite** — realized P&L is precisely known only at trade completion
- **Record-completeness** — a well-documented trade includes: thesis, entry time/price/size, stop, target, exit time/price, and process evaluation
- **Independence** — ideally, trades are statistically independent; correlated trades make performance statistics misleading

## Behavior
```
Given: a validated setup, a defined thesis, and available capital
Apply: enter → monitor and manage position → exit when criteria met
Yield: completed trade record: entry(time, price, size) + exit(time, price, trigger) + realized_pnl + process_notes
```

## Interactions
- **thesis** — every trade is defined by a thesis; the trade closes when the thesis is confirmed, falsified, or timed out
- **enter** — the first operation of a trade
- **exit** — the final operation of a trade
- **P&L** — each trade contributes its realized P&L to the running total
- **review** — each trade is reviewed after exit to evaluate process quality

## Failure Modes
- **Open-ended trades** — positions that never reach a defined exit; these are not trades but indefinite holdings
- **Thesis forgetting** — entering a trade with a thesis and then forgetting what it was; managing by P&L rather than thesis
- **Chained trades** — treating multiple separate thesis as one trade because they share an instrument; each thesis should be a separate trade
- **Under-documentation** — not recording the thesis at entry; review becomes impossible

## Composes Into
- **book** — the set of all open trades at any moment
- **P&L** — the reduction of all trades into a running sum
- **expectancy** — the average P&L per trade across a sufficient sample
- **performance-attribution** — decomposition of trade P&L by strategy, factor, and time

## uncode.it Analog
**compose** — A trade is compose applied to the trading primitives: enter ∘ monitor ∘ manage ∘ exit. Just as compose chains functions in sequence so that the output of each becomes the input to the next, a trade chains operations so that the position established by enter is managed by monitor, refined by position-management, and resolved by exit, producing a realized P&L as the composed output.
