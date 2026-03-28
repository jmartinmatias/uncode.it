---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: latency
---

# Liquidity — L0 Investing Primitive

## Primitive
The ease with which an asset can be converted to cash at or near its fair value without significant market impact or waiting period.

## Role
Liquidity is the option to exit. It is not free — illiquid assets typically offer an illiquidity premium to compensate for the constraint — but it is not optional: an investor who needs capital and holds illiquid assets is a forced seller at whatever price the market offers. Liquidity also determines how efficiently price discovery works; illiquid markets mean prices diverge more from value for longer, creating opportunities for patient capital willing to accept the illiquidity.

## Properties
- **Bid-ask spread** — the cost of immediate liquidity; wider spreads signal lower liquidity and higher transaction friction
- **Market depth** — how much can be sold without moving the price; small-cap stocks and private assets have shallow depth
- **Time to conversion** — how long from decision to cash: public stocks settle in two days; private equity takes months to years
- **Price impact** — how much the act of selling moves the price against you; larger positions in less liquid markets suffer more
- **Forced sale risk** — illiquid assets held by investors with liquidity needs become forced sales at distressed prices
- **Liquidity cycle** — liquidity is abundant in bull markets and evaporates in crises; always assume less liquidity is available than appears

## Behavior
```
Given: an asset and a defined quantity to convert to cash
Apply: attempt conversion at fair value within a defined time window
Yield: cash received, time elapsed, and price impact incurred — all three matter
```

## Interactions
- **capital** — liquidity determines how quickly capital can be redeployed; illiquid capital is committed capital
- **risk** — illiquidity is a risk amplifier; forced sellers always lose
- **price** — illiquid assets can trade at larger discounts to value because fewer buyers participate
- **sell** — the operation that converts assets to cash; liquidity determines the terms of this conversion
- **liquidity-management** — the system-level process for maintaining sufficient liquid capacity

## Failure Modes
- **Liquidity illusion** — assuming that because an asset was liquid last week, it will be liquid in a crisis; liquidity disappears when most needed
- **Liquidity mismatch** — holding long-duration illiquid assets funded by short-duration liquid obligations (classic bank crisis structure)
- **Over-liquidity** — holding so much cash and liquid assets that returns are chronically suppressed; liquidity has an opportunity cost
- **Liquidity premium dismissal** — refusing to invest in illiquid assets without recognizing that the extra return is compensation for a real constraint

## Composes Into
- **sell** — liquidity determines the terms on which the sell operation executes
- **liquidity-management** — the system for maintaining adequate liquid reserves
- **portfolio-construction** — position sizing must account for the ability to exit positions
- **private-equity** — specifically structures around accepting illiquidity in exchange for premium returns

## uncode.it Analog
**latency** — Liquidity is the latency of capital conversion: how long before the `Ok(cash)` result is accessible from a sell operation. High liquidity means near-zero latency; illiquid private assets have latency measured in months or years. Like system latency, liquidity degrades under load (crisis conditions) and must be budgeted for, not assumed.
