---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: state
---

# Book — L2 Trading Primitive

## Primitive
The complete set of a trader's open positions and pending orders at a moment in time; the trader's current market state.

## Role
The book is what the trader is. At any moment, the complete set of positions and orders defines the trader's exposure, risk, and P&L sensitivity. Before any new order is placed, the book must be consulted: does this new position add to existing concentration? Does it hedge an existing exposure or add to it? Does the aggregate risk of the book stay within limits? Traders who ignore their book — who think of each trade in isolation — make systematic errors in risk management.

## Properties
- **Completeness** — the book includes every open position and every pending order; missing either creates a false picture
- **Real-time requirement** — the book is only meaningful as a real-time snapshot; a book that is minutes old in a fast market is stale
- **Aggregation** — the book is the aggregation layer; aggregate metrics (total exposure, net delta, gross long/short) are book-level concepts
- **Cross-position correlation** — positions in the book are not independent; their correlations determine aggregate risk
- **Venue consolidation** — modern traders operate across multiple venues; the book must consolidate positions across all of them

## Behavior
```
Given: a continuous stream of fills, cancels, and expirations across all instruments and venues
Apply: maintain running position state for each instrument; aggregate to book level
Yield: complete book state: {instrument: (direction, size, cost_basis, unrealized_pnl)} for all open positions
       + pending orders for each instrument
```

## Interactions
- **position** — the book is the collection of all individual positions
- **exposure** — aggregate book exposure is the sum of all position exposures with correlation adjustments
- **P&L** — book-level unrealized P&L is the sum of all position unrealized P&Ls
- **order-management-system** — the OMS maintains the book in real time
- **risk-system** — real-time book state is the primary input to risk monitoring

## Failure Modes
- **Stale book** — operating from a book state that does not reflect recent fills; positions taken or exited are not reflected
- **Partial book** — missing positions from some venues; aggregate risk calculation is incorrect
- **Book blindness** — placing new orders without checking the current book state; creates unintended concentration
- **Order vs. position confusion** — treating pending orders as if they were filled positions; overstating exposure

## Composes Into
- **portfolio** — the book viewed through the lens of correlations and aggregate risk factor exposures
- **exposure** — aggregate position risk derived from the book
- **risk-system** — real-time book monitoring is the foundation of risk management

## uncode.it Analog
**state** — The book is the state of the trading system: the accumulated result of all prior operations (fills), the input to all future operations (new orders), and the determinant of all current risk and P&L measures. Just as program state must be consistent for computations to be meaningful, the book must be accurate and complete for any risk, sizing, or position management decision to be valid.
