---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: apply
---

# Execute — L1 Trading Primitive

## Primitive
Send an order to market, interact with the matching engine, and receive a fill; the moment at which intention becomes transaction.

## Role
Execute is the operation that makes trading real. Every analysis, signal, and decision remains hypothetical until execute sends an order to a venue and receives a fill. Execution quality — the difference between intended and actual fill price — directly affects strategy performance. Strategies with thin edges can be rendered unprofitable by poor execution. Execute encompasses not just order submission but the entire lifecycle of price interaction, partial fill management, and fill quality assessment.

## Properties
- **Determinism failure** — unlike most computational operations, execute is non-deterministic; the fill price may differ from the intended price
- **Latency sensitivity** — in competitive strategies, execution latency (microseconds to milliseconds) determines whether you get the fill or the next participant does
- **Fill quality measurement** — execution quality is measured as slippage from VWAP, arrival price, or other benchmarks
- **Partial fill handling** — large orders often receive partial fills; the executor must decide whether to continue (at market) or rest (at limit) for the remainder
- **Market impact** — execution of large orders moves price against itself; the cost of execution increases non-linearly with size

## Behavior
```
Given: a routed order with direction, quantity, price conditions, and target venue
Apply: transmit order to matching engine; await interaction with resting liquidity
Yield: Ok(fill: price, quantity, timestamp, venue) for each execution event
       — may produce multiple partial fills; aggregate to compute effective fill price
       Err(rejected: reason) if order violates venue rules or risk limits
```

## Interactions
- **route** — routing determines the venue; execute interacts with that venue's matching engine
- **order** — execute processes an order and returns a fill or rejection
- **fill** — the output of a successful execute is one or more fills
- **slippage** — the difference between intended and actual fill price; measures execution quality
- **market-impact** — large executions create market impact; execution algorithms minimize it

## Failure Modes
- **Execution algorithm mismatch** — using a VWAP algo for a time-sensitive trade; using aggressive algo for a patient accumulation
- **Fill confirmation lag** — acting on a position before confirming fill; risk exposure is ambiguous
- **Partial fill blindness** — assuming full fill without confirming; actual exposure differs from intended
- **Latency induced decay** — decision is valid when made; by the time execute completes, market has moved and fill is worse

## Composes Into
- **fill** — the direct output of a successful execute
- **trade** — execute is the operational core of every trade
- **execution-system** — the infrastructure that makes execute reliable at scale

## uncode.it Analog
**apply** — Execute is apply with the market as the function: it takes the order (argument) and applies it to the market (function), producing a fill (result). Just as apply invokes a function with given arguments and returns the result, execute submits an order to the market's matching function and returns the fill. The key difference is that the market function is non-deterministic and adversarial — it does not guarantee the output matches the input specification.
