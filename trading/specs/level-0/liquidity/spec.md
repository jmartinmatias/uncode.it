---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: capacity
---

# Liquidity — L0 Trading Primitive

## Primitive
The ease with which an asset can be bought or sold without materially moving its price; the capacity of the market to absorb trades.

## Role
Liquidity determines whether a trading strategy is executable at scale. A strategy that generates positive expectancy on paper becomes unprofitable if market impact costs exceed the edge when trading at realistic sizes. Liquidity also determines risk: illiquid positions cannot be exited quickly in adverse conditions, turning temporary losses into permanent ones. Every trading strategy has a capacity constraint — a maximum size beyond which it cannot be deployed without destroying its own edge.

## Properties
- **Depth** — how many shares/contracts can be transacted before price moves; measured by order book depth at each price level
- **Tightness** — how narrow is the bid-ask spread; reflects immediate cost of transacting
- **Resiliency** — how quickly does the order book replenish after a large trade; determines how quickly you can execute a follow-up
- **Immediacy** — how quickly can a trade be executed at approximately the current price
- **Strategy capacity** — the maximum position size a strategy can hold without its own trading becoming a significant fraction of daily volume

## Behavior
```
Given: an asset with a defined order book and average daily volume
Apply: a trader attempts to buy or sell a quantity Q
Yield: if Q << average daily volume: fill near quoted price with minimal impact
       if Q approaches daily volume: significant adverse price movement during execution
       if Q > daily volume: position cannot be entered or exited in one session
```

## Interactions
- **volume** — average daily volume is the primary liquidity proxy; higher volume = more liquidity
- **spread** — tight spread signals good liquidity; wide spread signals poor liquidity
- **market-impact** — the adverse price movement caused by a trader's own orders; larger in illiquid markets
- **volatility** — liquidity typically deteriorates in high-volatility regimes; spreads widen and depth falls
- **position** — position size must be calibrated to liquidity; rule of thumb: don't hold more than 10-20% of average daily volume

## Failure Modes
- **Capacity blindness** — running a strategy at sizes that constitute a significant fraction of daily volume, causing self-induced market impact
- **Liquidity illusion** — assuming that historical liquidity is available in stress conditions; liquidity evaporates exactly when needed most
- **Correlation during crises** — normally uncorrelated assets become correlated in liquidity crises; diversification fails at the worst time
- **Exit trap** — entering a position without verifying that it can be exited at acceptable cost; illiquid positions become involuntary long-term holds

## Composes Into
- **market-impact** — the consequence of trading beyond the market's liquidity capacity
- **slippage** — realized execution cost, which increases as liquidity decreases
- **dark-pool** — trading venue designed to provide liquidity without revealing order size to the market

## uncode.it Analog
**capacity** — Liquidity is the capacity primitive: it defines the throughput of the execution channel. Just as a channel has a capacity that, when exceeded, causes queuing, degradation, or failure, a market has a liquidity capacity that, when exceeded, causes adverse price movement (queuing), execution failure (partial fills), or inability to exit (capacity exhaustion). Strategy size must be matched to market capacity.
