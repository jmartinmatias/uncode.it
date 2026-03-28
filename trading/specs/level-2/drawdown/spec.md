---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: err
---

# Drawdown — L2 Trading Primitive

## Primitive
The peak-to-trough decline in account equity over a defined period; the measure of strategy pain and the diagnostic of strategy health.

## Role
Drawdown is the lived experience of trading. Every strategy has drawdowns — periods when recent losses exceed recent gains and the account is below its previous high. Drawdown measures the worst that has recently happened, and how long the strategy has been in a losing period. It is both a risk metric (how much can I lose from a peak?) and a psychological metric (can I survive this drawdown without abandoning the strategy at the bottom?). Maximum drawdown is the most intuitive single risk measure for discretionary traders.

## Properties
- **Peak reference** — drawdown is always measured from a prior peak (high-water mark), not from initial capital
- **Depth** — how far below the peak is the current equity; measured in dollars and percentage
- **Duration** — how long has the strategy been in drawdown; long duration drawdowns test strategy conviction severely
- **Recovery requirement** — a 10% drawdown requires 11% gain to recover; 50% drawdown requires 100% gain; asymmetry compounds with depth
- **Strategy-normal vs. strategy-break** — every strategy has an expected maximum drawdown; exceeding it signals possible strategy failure or regime change

## Behavior
```
Given: a time series of daily (or intraday) portfolio equity values
Apply: track rolling peak; compute current drawdown = (peak - current) / peak
Yield: current drawdown depth (%); max drawdown over period; drawdown duration (days since last peak)
       — alert when drawdown exceeds strategy-expected maximum: possible strategy failure
```

## Interactions
- **P&L** — drawdown is the adverse trajectory of the P&L curve
- **capital** — drawdown reduces trading capital; position sizing must decrease accordingly to maintain constant risk fraction
- **risk** — maximum drawdown is the primary tail-risk measure for strategy evaluation
- **expectancy** — strategies with positive expectancy still experience drawdowns; length and depth are the key variables
- **edge** — drawdowns within historical norms suggest edge is intact; drawdowns exceeding historical norms suggest edge may have decayed

## Failure Modes
- **Drawdown denial** — ignoring increasing drawdown because "the strategy works"; missing the signal that the regime has changed
- **Drawdown magnification** — maintaining full position sizes during drawdown; as capital declines, same size is a larger fraction of remaining capital
- **Premature strategy abandonment** — abandoning a strategy during a normal drawdown because it is psychologically painful; exactly when edge strategies should be continued
- **Recovery trading** — taking larger risks to recover from a drawdown faster; the most reliable way to turn a bad drawdown into a catastrophic one

## Composes Into
- **risk-system** — drawdown monitoring is a core risk system function; alert and limit triggers
- **performance-attribution** — drawdown periods are analyzed to understand what drove losses
- **edge-or-exit** — the philosophy of examining whether drawdown signals edge decay or normal variance

## uncode.it Analog
**Err** — Drawdown is accumulated Err depth: the running total of adverse outcomes that have not yet been recovered by subsequent Ok results. Just as a system in an error state has moved from its expected operating condition and must recover to resume normal function, a strategy in drawdown has moved below its high-water mark and must generate sufficient profits to recover. The depth and duration of drawdown measure how far the strategy is from its normal operating condition.
