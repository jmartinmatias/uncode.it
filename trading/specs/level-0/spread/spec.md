---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: loss
---

# Spread — L0 Trading Primitive

## Primitive
The gap between the best bid price (what the market will pay for the asset) and the best ask price (what the market will sell it for); the unavoidable cost of immediate execution.

## Role
Spread is the tax on trading. Every time a trader crosses the spread — buying at the ask or selling at the bid — they pay the spread as an immediate loss. In a market with a $10.00 bid and $10.02 ask, any trader who buys at market is immediately down $0.02 per share before price moves at all. Spread is the market maker's compensation for providing immediate liquidity. It is not negotiable for market orders. Strategies that trade frequently must generate edge greater than the spread multiplied by round-trip frequency or they are definitionally unprofitable.

## Properties
- **Bid-ask composition** — always expressed as ask minus bid; always positive in functioning markets
- **Liquidity inverse** — spreads narrow in liquid markets (large-cap stocks: pennies) and widen in illiquid markets (small-cap stocks, exotic FX: significant fractions of price)
- **Volatility correlation** — spreads widen during high volatility as market makers increase compensation for inventory risk
- **Time variation** — spreads narrow during active trading hours and widen at open, close, and overnight when liquidity thins
- **Round-trip cost** — the total spread cost for entering and exiting a position is approximately 2× the one-way spread

## Behavior
```
Given: a market with resting limit orders at best bid and best ask
Apply: a trader submits a market order (or a marketable limit order)
Yield: fill at ask (for buy) or bid (for sell); immediate P&L impact of -0.5 spread per side
```

## Interactions
- **price** — spread defines the two prices simultaneously available; bid and ask bracket the theoretical "fair" price
- **liquidity** — tight spreads indicate deep liquidity; wide spreads indicate shallow liquidity or high uncertainty
- **volatility** — market makers widen spreads when volatility rises to compensate for increased inventory risk
- **execute** — every execution crosses the spread or rests within it; execution quality is measured relative to spread
- **slippage** — for large orders, effective spread widens beyond quoted spread due to price impact

## Failure Modes
- **Spread blindness** — computing strategy P&L on mid-price without accounting for spread cost on each trade
- **Frequency underestimation** — not recognizing that high-frequency strategies pay spread on every round trip; edge must exceed spread × frequency
- **Illiquid market entry** — trading instruments with wide spreads without modeling the spread as a performance drag
- **Stale spread** — using a historical spread estimate in current conditions where volatility (and thus spreads) has changed

## Composes Into
- **slippage** — for large orders, spread plus market impact equals total execution cost
- **execution-system** — smart order routing minimizes effective spread paid
- **market-making** — the strategy of being on the other side of the spread (quoting bid and ask)

## uncode.it Analog
**loss** — Spread is the loss primitive: it is unavoidable friction that occurs every time a computation crosses a boundary. Just as certain computational operations have intrinsic costs (memory allocation, context switching) that cannot be eliminated, only minimized, spread is the intrinsic cost of market crossing that cannot be avoided for market orders — only factored into strategy design.
