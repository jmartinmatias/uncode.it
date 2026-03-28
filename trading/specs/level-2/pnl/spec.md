---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: reduce
---

# P&L — L2 Trading Primitive

## Primitive
Profit and loss: the running sum of all realized and unrealized gains and losses; the score of trading activity.

## Role
P&L is the ledger that all trading ultimately writes to. Realized P&L records outcomes from completed trades; unrealized P&L records current mark-to-market value of open positions. Together they produce the total P&L that measures the strategy's performance. P&L is simultaneously the most important and the most dangerous metric: important because it is the only objective measure of strategy performance; dangerous because optimizing for short-term P&L — at the expense of risk management and process quality — produces consistently bad long-term outcomes.

## Properties
- **Realized component** — P&L crystallized by closed trades; permanent, cannot be reversed
- **Unrealized component** — mark-to-market value of open positions; changes continuously with price; not permanent until realized
- **Time-period attribution** — P&L is meaningful only with a time period attached: daily P&L, monthly P&L, annual P&L
- **Risk-adjusted significance** — raw P&L without risk context is misleading; $10,000 profit on $100,000 capital differs from the same profit on $10,000,000
- **Benchmark relativity** — for institutional trading, P&L is compared to a benchmark; alpha is P&L above the benchmark

## Behavior
```
Given: a history of trades (realized) and current positions with current prices (unrealized)
Apply: sum all realized P&L from closed trades; compute unrealized P&L = (current price - cost basis) × size for each open position
Yield: total_pnl = realized_pnl + unrealized_pnl; daily/weekly/monthly series enables trend analysis
```

## Interactions
- **trade** — each completed trade contributes its realized P&L
- **position** — each open position contributes unrealized P&L; crystallized into realized when exited
- **drawdown** — drawdown is P&L measured from its peak; the cumulative adverse movement in the P&L curve
- **alpha** — the component of P&L above the market benchmark return
- **expectancy** — the average P&L per trade; P&L per unit of time or risk

## Failure Modes
- **P&L anchoring** — making exit decisions based on unrealized P&L amounts rather than thesis state; "I can't exit now, I'm down too much"
- **Mark-to-market illusion** — treating large unrealized P&L as realized; spending profits before they are crystallized
- **Gross vs. net confusion** — reporting gross P&L without deducting transaction costs; inflated performance picture
- **Period selection bias** — cherry-picking favorable time periods for P&L reporting; obscures actual strategy performance

## Composes Into
- **alpha** — P&L above the benchmark return
- **drawdown** — adverse P&L trajectory from peak
- **performance-attribution** — P&L decomposed by source

## uncode.it Analog
**reduce** — P&L is reduce applied to all trades: each trade contributes its realized P&L value, and the running accumulator sums them into a total. Just as reduce folds a sequence of elements into a single accumulated value using a combining function, P&L folds the sequence of trade outcomes into a running total using the sum function. The final reduced value is the strategy's complete financial record.
