---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: ratio
---

# Size — L1 Trading Primitive

## Primitive
Determine the quantity of an asset to trade given available capital, defined risk parameters, and the distance to the stop; the operation that converts risk tolerance into a specific number of units.

## Role
Sizing is where risk management becomes concrete. A trader cannot control whether a trade wins or loses, but they can completely control how much they risk on it. Sizing translates an abstract risk budget (e.g., "risk 1% of capital per trade") into a specific position quantity. The formula is deterministic: position size = (capital × risk fraction) / (entry price - stop price). Proper sizing ensures that no single trade can cause unacceptable damage, and that a run of losses stays survivable.

## Properties
- **Risk-derived** — position size is always a function of risk per trade, not a function of conviction
- **Stop-distance dependent** — a tighter stop allows larger position size; a wider stop requires smaller position; risk is constant
- **Capital-normalized** — sizing must reference current capital, not initial capital; drawdowns reduce the appropriate size
- **Liquidity-constrained** — maximum position size is also constrained by market liquidity; cannot exceed practical execution capacity
- **Strategy-consistent** — all trades in a strategy should use the same sizing methodology to make aggregate statistics meaningful

## Behavior
```
Given: capital C, risk fraction R (e.g., 0.01 for 1%), entry price E, stop price S
Apply: position size = (C × R) / |E - S|
       verify: size × avg daily volume < 10-20% to ensure liquidity
Yield: specific number of units to buy or sell; this is the maximum allowable position size for this trade
```

## Interactions
- **capital** — sizing always references current capital; position size scales down after drawdowns
- **stop** — the stop price determines the denominator; wider stop = smaller size
- **risk** — sizing is the primary mechanism for controlling risk per trade
- **volatility** — in volatility-adjusted sizing (ATR-based stops), position size inversely scales with volatility
- **portfolio** — aggregate sizes across all positions must be checked for total exposure

## Failure Modes
- **Fixed-share sizing** — buying the same number of shares regardless of stop distance; risk varies wildly across trades
- **Conviction scaling** — increasing size on "high conviction" trades; conviction does not reliably predict outcome
- **Post-drawdown over-sizing** — maintaining pre-drawdown sizes after capital has been reduced; effective risk fraction increases
- **Liquidity blindness** — sizing to risk formula without checking whether the resulting size is executable without significant market impact

## Composes Into
- **trade** — sizing is a prerequisite to entry; undefined size = no trade
- **risk-management** — sizing is the primary tool for risk management at the individual trade level
- **expectancy** — consistent sizing is required for expectancy calculations to be meaningful

## uncode.it Analog
**ratio** — Sizing is the ratio primitive: it expresses the position as a proportion of capital at a defined risk fraction, scaled by the specific stop distance of this trade. Just as ratio expresses a relationship between two quantities, sizing expresses the relationship between capital, risk tolerance, and stop distance, producing a specific quantity that maintains that relationship as a constant across all trades regardless of asset price or stop distance.
