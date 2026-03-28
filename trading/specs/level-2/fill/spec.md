---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: result
---

# Fill — L2 Trading Primitive

## Primitive
A completed execution of all or part of an order at a specific price and timestamp; the atomic record of a transaction between buyer and seller.

## Role
The fill is the immutable fact of trading. Unlike orders (intentions) and positions (accumulated state), fills are historical records of specific transactions that occurred at specific prices at specific times. They cannot be changed. A fill is the atomic unit of the trade audit trail. Aggregate fills from executing a large order produce the effective execution price; comparing that to the intended price produces the slippage measure that defines execution quality.

## Properties
- **Immutability** — fills are permanent records; they cannot be modified or reversed (only offset by new opposing fills)
- **Timestamp precision** — fills record the exact time of execution; in high-frequency contexts, precision is microseconds
- **Price definiteness** — each fill has a single, precise price at which the transaction occurred
- **Quantity definite** — each fill has a specific quantity; large orders may produce many partial fills at slightly different prices
- **Venue identification** — fills record which venue matched the order; critical for routing quality analysis

## Behavior
```
Given: an active order interacting with resting liquidity at a venue
Apply: matching engine pairs the order with contra-side liquidity at the agreed price
Yield: fill record: {order_id, timestamp, venue, direction, quantity, price, fees}
       — position updated immediately; order residual (if partial) remains open
```

## Interactions
- **order** — fills are the result of order execution; each fill partially or fully completes an order
- **position** — fills update position state; each fill changes size and average cost basis
- **slippage** — comparing aggregate fill price to intended price measures execution quality
- **execute** — execute is the operation; fill is the record of its outcome
- **P&L** — realized P&L is computed from the fill prices of opening and closing trades

## Failure Modes
- **Fill confirmation lag** — not receiving fill confirmation before acting; assuming fill when not yet confirmed
- **Partial fill blindness** — treating a partial fill as a complete fill; position is smaller than intended
- **Price improvement neglect** — not tracking when fills improve on the intended price; missing the positive tail of execution quality
- **Duplicate fill processing** — counting a fill twice due to system issues; position state becomes incorrect

## Composes Into
- **trade** — fills compose into a trade record when the aggregate entry and exit fills are combined
- **P&L** — realized P&L is computed from fill prices
- **execution-system** — fill processing is a core execution system function

## uncode.it Analog
**result** — Fill is the result Ok: it is the successful outcome of an order submission, carrying the specific price and quantity at which the transaction was completed. Just as result Ok wraps a successful computation's output, fill Ok wraps a successful order's execution: Ok(fill: {price, quantity, timestamp}). A rejected order is result Err. A partial fill is a partial Ok — some success, with a remaining open order for the rest.
