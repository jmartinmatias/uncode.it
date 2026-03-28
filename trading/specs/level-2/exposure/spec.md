---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: reduce
---

# Exposure — L2 Trading Primitive

## Primitive
The aggregate risk taken across all positions; the total amount that could be lost if all positions move adversely simultaneously.

## Role
Exposure is the portfolio's risk summary. While individual position risk tells you what you stand to lose on a single trade, exposure tells you what you stand to lose on all trades simultaneously — the scenario that happens in market crises when correlations spike. Exposure management is the discipline of ensuring that even in a worst-case correlated scenario, losses stay within survivable bounds. Gross exposure (sum of all absolute positions) and net exposure (long minus short) tell different stories about different risks.

## Properties
- **Gross exposure** — sum of all absolute position values regardless of direction; total capital at risk in all scenarios
- **Net exposure** — sum of long positions minus sum of short positions; directional market sensitivity
- **Factor exposure** — aggregate sensitivity to systematic factors: market, sector, duration, credit
- **Concentration** — exposure to any single name, sector, or factor as a fraction of total; the source of specific tail risk
- **Leverage ratio** — gross exposure divided by capital; measures how much borrowed money amplifies the capital

## Behavior
```
Given: all open positions with sizes and current prices
Apply: compute gross_exposure = Σ|size × price| for all positions
       compute net_exposure = Σ(size × price × direction) for all positions
       compute factor_exposure = Σ(size × price × factor_loading) for each factor
Yield: exposure dashboard: gross, net, by factor, by sector, by name; flags any concentration above policy limits
```

## Interactions
- **position** — each position contributes to aggregate exposure
- **portfolio** — exposure is the aggregate risk measure of the portfolio
- **risk-system** — real-time exposure monitoring and limit enforcement
- **hedge** — hedges reduce specific exposure components without eliminating the primary position
- **capital** — exposure relative to capital determines leverage; gross exposure / capital = leverage ratio

## Failure Modes
- **Net exposure complacency** — low net exposure but high gross exposure; individual positions can still cause large losses even if they offset in aggregate
- **Factor exposure blindness** — seemingly diversified gross exposure concentrated in a single factor (e.g., all tech, different sectors)
- **Leverage creep** — gradually increasing gross exposure as profits accumulate; leverage rises without explicit decision
- **Correlation-adjusted exposure neglect** — using gross exposure without adjusting for the correlations that determine actual stress-scenario loss

## Composes Into
- **risk-system** — exposure monitoring is a core function
- **portfolio** — exposure is the risk summary of the portfolio
- **performance-attribution** — exposure to specific factors explains attribution

## uncode.it Analog
**reduce** — Exposure is reduce applied to all position risks: each position's risk contribution is added to the running aggregate, producing the total portfolio exposure. Just as reduce folds a list of values into one with an accumulator function, exposure folds the list of position risks into a single portfolio-level risk number. The key complexity is that positions must be combined with their correlation structure, not simply summed.
