---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: timeout
---

# Cancel — L1 Trading Primitive

## Primitive
Withdraw an unexecuted order from the market before it fills; stop waiting for a price that may not come.

## Role
Cancel is the mechanism by which a trader retains optionality. Once an order is submitted, the trader is committed to that price if it is reached. Cancel undoes that commitment before execution occurs. It is used when market conditions change, the setup is invalidated, or the trading decision was wrong. Unmanaged open orders are dangerous — they can execute at any time, in market conditions that have changed since submission. Active order management requires continuous monitoring and willingness to cancel.

## Properties
- **Pre-execution only** — cancel only applies to orders that have not yet filled; a filled order can only be reversed by a new opposing trade
- **Partial fill interaction** — if an order has partially filled, cancel applies to the unfilled remainder; the filled portion is irreversible
- **Latency risk** — in fast markets, a cancel instruction may race with a fill; the order may fill in the time it takes the cancel to reach the exchange
- **Order identification** — cancel requires precise order identification; wrong order ID results in wrong cancel
- **GTC management** — good-till-cancelled orders that are not reviewed regularly accumulate and create hidden risk

## Behavior
```
Given: an open, unexecuted order with a known order ID
Apply: submit cancel instruction to venue where order resides
Yield: Ok(cancelled) if order not yet filled — position unchanged, capital intention released
       Err(already_filled) if order executed before cancel arrived — position now exists
```

## Interactions
- **order** — cancel operates on an existing order; the order must be identified and still open
- **execute** — cancel races with execute; in fast markets, both may happen simultaneously
- **monitor** — monitoring open orders enables timely cancellation when conditions change
- **time** — time-in-force (IOC, DAY, GTC) determines when orders auto-cancel without explicit instruction

## Failure Modes
- **Cancel race loss** — submitting a cancel that arrives after the fill; position is established when expected to be flat
- **Wrong order cancelled** — cancelling the wrong order due to ID confusion; intended order remains live, wrong order removed
- **GTC accumulation** — failing to cancel old GTC orders; stale orders execute in changed market conditions
- **Cancel paralysis** — cancelling good limit orders every time price moves; never getting filled on valid setups

## Composes Into
- **order-management-system** — tracks order states and facilitates timely cancellation
- **execute** — cancel and execute are dual operations on the same order lifecycle

## uncode.it Analog
**timeout** — Cancel is the timeout primitive fired: the trader decides the computation (waiting for price to reach the order) has run long enough without producing the desired result, and terminates it. Just as timeout cancels a computation that exceeds its allowed duration, cancel terminates an order that is no longer desirable given changed conditions, releasing the reserved resource (capital intention) for reallocation.
