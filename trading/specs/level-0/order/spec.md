---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: result
---

# Order — L0 Trading Primitive

## Primitive
An instruction to buy or sell a specified quantity of an asset at specified conditions; the atomic unit of market interaction.

## Role
The order is how a trader's intention becomes market action. Every analysis, signal, thesis, and decision must eventually become an order to have any effect. Orders carry complete specification: asset, direction, quantity, price conditions, and time-in-force. They interact with market structure — matching engines, order books, routing systems — and return a result: filled, partially filled, or rejected. The order is the boundary between private intention and public market interaction.

## Properties
- **Direction** — buy or sell; establishes or reduces long or short exposure
- **Quantity** — how many units to transact; must be specified before submission
- **Price condition** — market (any price, immediate fill), limit (fill only at specified price or better), stop (trigger at specified price, then execute)
- **Time-in-force** — duration the order remains active: GTC (good till cancelled), DAY (cancel at close), IOC (immediate or cancel), FOK (fill or kill)
- **Venue** — which exchange, dark pool, or market maker receives the order; affects fill quality and information leakage

## Behavior
```
Given: a trader's intention (direction, quantity, price conditions) and a venue with matching capability
Apply: submit order to matching engine; await interaction with resting liquidity
Yield: Ok(fill) with price, quantity, and timestamp — or Err(rejected | cancelled | expired) with reason
```

## Interactions
- **price** — orders interact with prices; limit orders specify a price; market orders accept the current price
- **liquidity** — insufficient liquidity means orders go unfilled or partially fill at worse prices
- **spread** — market orders cross the spread; limit orders can rest inside the spread
- **execute** — the operation that sends an order to market and processes the result
- **cancel** — the operation that withdraws an unexecuted order

## Failure Modes
- **Overfitting to price** — submitting a limit order at a price that never gets hit; position not entered while opportunity passes
- **Market impact blindness** — submitting a large market order without considering how it will move price against itself
- **Venue mismatch** — routing an order to a venue with insufficient liquidity for the instrument
- **Time-in-force error** — GTC orders left open accidentally; DAY orders expire before thesis plays out

## Composes Into
- **fill** — the completed execution of all or part of an order
- **execute** — the operation that processes an order through the market
- **order-management-system** — the system that tracks all orders across their lifecycle

## uncode.it Analog
**result** — An order is the result primitive of trading: it terminates with either Ok(fill) or Err(rejected/cancelled/expired). Just as result encodes the outcome of a computation that may succeed or fail, an order encodes a market interaction that may succeed (fill) or fail (reject/cancel). The order's price-condition is the specification of what constitutes Ok.
