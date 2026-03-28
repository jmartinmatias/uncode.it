---
reviewed: 2026-03-28
level: L5
type: strategy
uncode_analog: cache
---

# High-Frequency — L5 Trading Primitive

## Primitive
Trade at microsecond to millisecond time scales where technology infrastructure is the primary competitive advantage; extract tiny edges from enormous trade volumes.

## Role
High-frequency trading (HFT) is the strategy where the competitive advantage is speed, not analysis. At microsecond scale, the question is not "what should the price be?" but "what will the next order be, and can I react to it faster than competitors?" HFT firms win by being physically closer to exchanges (co-location), having faster network connections, and processing market data faster. The edges are tiny — fractions of a tick — but applied at millions of trades per day, they accumulate to significant returns. HFT provides liquidity and improves price discovery; it also creates new risks of flash crashes and market instability.

## Properties
- **Latency obsession** — the primary performance metric is round-trip latency; microseconds matter; physical co-location at exchange data centers is standard
- **Technology as edge** — the primary competitive advantage is hardware and software infrastructure, not analytical insight
- **Tiny per-trade edge** — individual trade edge is measured in fractions of a tick; scale requires massive trade volume
- **Zero overnight** — HFT strategies typically carry no overnight positions; all positions are flat at close
- **Regulatory complexity** — HFT is heavily regulated; specific strategies (quote stuffing, layering) are illegal; compliance infrastructure is required

## Behavior
```
Given: real-time market data feeds (direct exchange connections, not consolidated tape delays)
Apply: identify microstructure signal (order flow imbalance, quote update, correlation between venues)
       submit order within microseconds; collect small profit; cancel remaining order if not filled immediately
Yield: millions of tiny profitable trades per day; aggregate P&L significant despite tiny per-trade edge
```

## Interactions
- **execution-system** — the execution system is the product; it must be optimized to sub-millisecond latency
- **market-making** — much HFT is electronic market-making; quote and fill at sub-millisecond speed
- **scalping** — HFT is algorithmic scalping at extreme speed
- **order-flow** — HFT firms analyze order flow in real time to predict very short-term price movements

## Failure Modes
- **Latency arms race** — the competition to be fastest is expensive and technically endless; each improvement in speed is rapidly matched
- **Flash crash contribution** — HFT withdrawal of liquidity in stressed markets amplifies price dislocations
- **Regulatory change** — regulatory changes to exchange fee structures, minimum quote durations, or specific HFT practices can eliminate edges overnight
- **Technology failure** — a software bug in an HFT system can submit millions of erroneous orders in seconds; Knight Capital ($440M loss in 45 minutes)

## Composes Into
- **market-making** — HFT market-making is the dominant form of liquidity provision in modern markets
- **execution-system** — HFT infrastructure is the extreme form of execution system optimization
- **algorithmic-revolution** — HFT is the apex of the shift from human to algorithmic market participation

## uncode.it Analog
**cache** — High-frequency trading is the cache strategy applied to market data and price prediction: it maintains an extremely fast, in-memory model of the current market state, responding to queries (incoming orders, quote updates) from cached data rather than expensive recomputation. Just as a cache wins by reducing latency through pre-computation and local storage, HFT wins by reducing response latency through faster market data processing and local execution infrastructure.
