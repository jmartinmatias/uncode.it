---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: switch
---

# Sector Rotation — L3 Investing Primitive

## Primitive
Shift portfolio allocation among economic sectors based on the current and anticipated position in the business cycle; each sector tends to outperform in different phases of the economic cycle.

## Role
Different sectors of the economy have different sensitivity to the economic cycle. Cyclical sectors (financials, industrials, materials) outperform when the economy is accelerating; defensive sectors (utilities, consumer staples, healthcare) outperform when the economy is slowing. Sector rotation attempts to overweight sectors that should outperform the next phase and underweight those expected to lag. This requires a macro view on the economic cycle — which makes it analytically demanding and cognitively challenging to sustain through cycle turns.

## Properties
- **Cycle phase dependency** — sector rotation is calibrated to economic cycle position: early cycle (financials, consumer discretionary), mid cycle (technology, industrials), late cycle (energy, materials), recession (utilities, healthcare, staples)
- **Macro view requirement** — sector rotation requires a view about economic cycle position; investors without macro conviction should not attempt it
- **Lead-lag complexity** — markets anticipate economic developments by 6-12 months; by the time the cycle phase is obvious, sector rotation has already occurred
- **Transaction cost** — systematic rotation incurs turnover costs and tax events; implementation costs erode theoretical alpha
- **Factor interaction** — sector tilts create factor exposures; overweighting cyclicals is partially equivalent to overweighting the value and size factors

## Behavior
```
Given: a view on economic cycle position (early/mid/late/recession) and a sector allocation map
Apply: overweight sectors historically associated with outperformance in the current phase; underweight lagging sectors
Yield: a sector-tilted portfolio positioned for the anticipated cycle phase, with reduced exposure to likely laggards
```

## Interactions
- **allocate** — sector rotation implements allocation shifts across sectors
- **market-cycle-theory** — the theoretical basis for why sector rotation should work
- **rebalance** — rotation implements sector target weight changes
- **portfolio-construction** — sector weights are a dimension of portfolio design

## Failure Modes
- **Cycle position error** — misidentifying where in the cycle the economy is; rotating into late-cycle sectors at mid-cycle
- **Over-rotation** — making large sector bets based on macro views that are highly uncertain
- **Timing slippage** — rotating into the sector that should outperform after it has already outperformed; markets price anticipated cycle phases quickly
- **Ignoring individual security selection** — sector rotation can distract from the more reliable bottom-up work of identifying undervalued businesses regardless of sector

## Composes Into
- **portfolio-construction** — sector allocation is a dimension of portfolio design
- **portfolio-management** — sector rotation is an ongoing management activity
- **market-cycle-theory** — sector rotation implements this framework operationally

## uncode.it Analog
**switch** — Sector rotation is a `switch` statement keyed on economic cycle position: `switch(cycle_phase) { case early: overweight_financials_and_discretionary; case late: overweight_staples_and_utilities; ... }`. Like a `switch` that routes execution based on a categorical variable, sector rotation routes capital based on the current (and anticipated) phase of the economic cycle.
