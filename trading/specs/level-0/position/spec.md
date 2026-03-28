---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: state
---

# Position — L0 Trading Primitive

## Primitive
The current holding in an asset: direction (long or short), size, and cost basis; the accumulated result of all prior orders in that asset.

## Role
Position is the trader's current state. It encodes what the trader owns (long) or owes (short), how much, and at what average price. All risk measurement, P&L calculation, and trading decisions begin from current position state. A position of zero means no exposure and no P&L sensitivity. A large long position means the trader profits from price rises and suffers from price declines — and the magnitude of both scales with position size. Position is what every trade modifies and what every risk system monitors.

## Properties
- **Direction** — long (profit from price rise) or short (profit from price decline); flat means no position
- **Size** — the quantity held; scales all P&L and risk linearly
- **Cost basis** — the average price at which the position was entered; determines break-even and unrealized P&L
- **Age** — how long the position has been held; affects tax treatment, carry costs, and psychological attachment
- **Instrument-specificity** — a position in AAPL and a position in SPY are different positions even if related; must be tracked separately

## Behavior
```
Given: a sequence of fills (buys and sells) in a specific asset
Apply: accumulate fills into running position: direction = net direction; size = net quantity; cost basis = weighted average
Yield: current position state: (asset, direction, size, cost_basis, unrealized_pnl_at_current_price)
```

## Interactions
- **price** — unrealized P&L = (current price - cost basis) × size × direction_sign
- **risk** — position size is the primary driver of risk magnitude; larger positions mean larger potential losses
- **capital** — position ties up capital (or margin); the ratio of position value to capital determines leverage
- **stop** — a price level that triggers automatic reduction of position to limit loss
- **exposure** — aggregate position across all assets determines total exposure

## Failure Modes
- **Position blindness** — not knowing current position state before entering new orders; can result in unintended doubling or contradiction
- **Average-down trap** — adding to a losing position to reduce cost basis; increases risk at the moment of maximum pain
- **Forgotten position** — maintaining a position that is no longer monitored; overnight or weekend gaps create unmanaged risk
- **Sizing inconsistency** — different position sizes across similar trades; makes risk management incoherent

## Composes Into
- **book** — the complete set of positions across all assets
- **exposure** — aggregate risk across all positions
- **P&L** — running sum of all position changes and their outcomes
- **portfolio** — positions viewed with their correlations and aggregate risk properties

## uncode.it Analog
**state** — Position is the state primitive of trading: it is the accumulated result of all prior operations (orders) and the input to all future operations. Just as state persists between function calls and determines the behavior of future operations, position persists between trades and determines the risk, P&L sensitivity, and decision context of all future trading decisions.
