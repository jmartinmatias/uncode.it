---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: loss
---

# Slippage — L2 Trading Primitive

## Primitive
The difference between the expected execution price and the actual fill price; the total execution cost that includes both spread and market impact.

## Role
Slippage is the hidden tax on trading — often more significant than commission, frequently ignored in backtesting, and consistently underestimated by traders who model execution on mid-price. Slippage has two components: the spread (paid by any market taker, proportional to order size up to the inside spread), and market impact (price movement caused by the order itself, growing non-linearly with order size relative to daily volume). Strategies must be tested with realistic slippage assumptions; without this, backtests are systematically optimistic.

## Properties
- **Spread component** — unavoidable for market orders; approximately half the bid-ask spread per side
- **Impact component** — the price movement caused by the order; zero for small orders in liquid markets, grows non-linearly for large orders
- **One-way vs. round-trip** — each leg of a trade incurs slippage; total round-trip slippage is the sum of entry and exit
- **Non-linearity** — slippage grows faster than linearly with order size; a 10× larger order does not produce 10× more slippage
- **Model dependence** — the square-root impact model (impact ∝ sqrt(volume fraction)) is the industry standard for institutional order sizing

## Behavior
```
Given: an order of size Q in a market with bid-ask spread S and average daily volume V
Apply: estimate_slippage = (S/2) + k × σ × sqrt(Q/V)
       where k is an empirical constant (≈ 0.1-0.5), σ is daily volatility, Q/V is participation rate
Yield: expected slippage cost per share; multiply by Q for total expected slippage cost
       — compare to expected profit per trade to determine if strategy is viable at this size
```

## Interactions
- **spread** — the spread component of slippage; unavoidable for market orders
- **liquidity** — lower liquidity means higher slippage for same order size
- **volume** — order size as a fraction of daily volume drives the impact component
- **market-impact** — slippage is the observable measure of market impact
- **edge** — a strategy's edge must exceed expected slippage to be viable; slippage kills thin-edge strategies first

## Failure Modes
- **Zero-slippage backtesting** — backtesting on mid-price or last-trade price without modeling spread or impact; results cannot be replicated live
- **Fixed-slippage assumption** — assuming slippage is constant regardless of order size; ignores the non-linear impact component
- **Participation rate blindness** — not computing order size as a fraction of daily volume; high participation rates have high impact
- **Slippage asymmetry** — underestimating slippage when entering (optimistic) and overestimating when exiting (fear); systematic bias in performance estimation

## Composes Into
- **execution-system** — execution algorithms minimize slippage through smart routing and timing
- **performance-attribution** — slippage is a component of transaction cost attribution
- **edge** — net edge = gross edge - slippage - commissions - financing costs; slippage often dominates

## uncode.it Analog
**loss** — Slippage is the loss primitive at execution scale: it is the unavoidable friction that occurs when an order crosses the boundary from intention to execution. Just as spread is the loss paid for immediacy, slippage is the additional loss paid for size — the cost of needing to transact more than the market can absorb at the current price without moving it adversely.
