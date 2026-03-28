---
reviewed: 2026-03-28
level: L7
type: microstructure
uncode_analog: side-effect
---

# Market-Impact — L7 Trading Primitive

## Primitive
The adverse price movement caused by a trader's own orders; the cost of needing to trade more than the current market can absorb at the current price.

## Role
Market impact is the fundamental scaling problem of trading. A signal that generates 5% annual alpha for a $1M strategy may generate only 2% for a $100M strategy and zero for a $1B strategy, because the orders themselves move prices adversely. Impact makes every strategy capacity-constrained. Understanding and modeling market impact is essential for institutional trading: position sizes must be calibrated to the market's capacity, execution must be spread over time to minimize impact, and alpha estimates must be net of impact costs.

## Properties
- **Non-linearity** — impact grows faster than linearly with order size; doubling order size more than doubles impact
- **Temporary vs. permanent** — temporary impact fades after the order is complete; permanent impact reflects the information content of the trade and does not fade
- **Square-root model** — the industry-standard approximation: impact ≈ σ × sqrt(Q/V), where σ is volatility, Q is order size, V is average daily volume
- **Venue dependence** — impact is higher in less liquid venues and during lower-liquidity periods (open, close, overnight)
- **Strategy self-reference** — a strategy's own trades generate impact that is a cost of running the strategy; this cost must be modeled in capacity calculations

## Behavior
```
Given: an order of size Q in a market with daily volume V and volatility σ
Apply: estimate temporary impact = k × σ × sqrt(Q/V), where k ≈ 0.5 (market-specific)
       spread execution over time (T) to reduce temporary impact: impact ∝ sqrt(Q/(V×T))
Yield: expected impact cost per share; total cost = impact × Q; net alpha = gross alpha - impact cost
```

## Interactions
- **liquidity** — lower liquidity means higher market impact for the same order size
- **slippage** — slippage is the observable measure of realized market impact
- **execution-system** — execution algorithms minimize market impact through timing and venue selection
- **alpha** — net alpha = gross alpha - impact cost; at capacity, impact cost equals gross alpha
- **scale** — spreading execution over time reduces impact; time buys lower impact at the cost of slower position accumulation

## Failure Modes
- **Ignoring impact in capacity estimation** — assuming a strategy can scale indefinitely without modeling impact degradation
- **Aggressive execution** — trading too fast relative to daily volume; impact consumes all available alpha
- **Feedback loop** — impact moves price adversely, causing a signal that triggers more trading in the same direction, causing more impact
- **Impact asymmetry** — impact on entry vs. exit may differ; strategies that are easy to enter may be hard to exit in adverse conditions

## Composes Into
- **execution-system** — execution system minimizes market impact through smart routing and algorithms
- **slippage** — total slippage = spread component + market impact component
- **alpha** — net alpha is gross alpha minus all costs, of which market impact is typically the largest

## uncode.it Analog
**side-effect** — Market impact is the side effect of executing a trade: the act of transacting changes the state of the market (price level), which affects subsequent transactions. Just as a side effect in a computation changes external state beyond the function's return value, market impact changes the market's price state beyond the trade's intended position change. The side effect is unavoidable, must be modeled, and becomes dominant at large scale.
