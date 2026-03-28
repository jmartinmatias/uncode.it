---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: guard
---

# Margin of Safety — L2 Investing Primitive

## Primitive
The gap between an asset's estimated intrinsic value and its current purchase price; the buffer that makes an investment safe even when the value estimate is wrong.

## Role
Margin of safety is Graham's central contribution to investing philosophy. It acknowledges that intrinsic value is an estimate, not a fact, and that all estimates contain error. By purchasing at a price substantially below even a conservative estimate of value, the investor creates a buffer that absorbs errors in the estimate. If the business is worth $100 and you pay $60, you can be wrong by 40% and still not lose money. If you pay $95, a small estimation error produces a loss. Margin of safety is not just about return — it is primarily about survival.

## Properties
- **Valuation-relative** — margin of safety is calculated as (intrinsic value - price) / intrinsic value; requires a valuation estimate
- **Error absorption** — the primary function is to absorb estimation errors, not to maximize upside
- **Conservative valuation basis** — the value estimate used should be conservative (low growth assumptions, high discount rate) before applying the margin; double conservatism
- **Asset-type variation** — required margin of safety varies by asset quality: high-quality businesses need smaller margins than cyclical or leveraged businesses
- **Pre-condition, not afterthought** — margin of safety is a buy condition, not a post-purchase calculation; you either have it at purchase or you don't
- **Catalyst independence** — margin of safety provides return even if no positive catalyst materializes; the asset can be acquired and held until market recognizes the value

## Behavior
```
Given: an estimated intrinsic value V (conservative estimate) and current market price P
Apply: calculate margin = (V - P) / V; proceed only if margin exceeds the threshold for this asset type
Yield: a purchase protected by a buffer against estimation error, with adequate room for the investment to succeed even if assumptions prove overly optimistic
```

## Interactions
- **value** — margin of safety is the gap between this and price
- **price** — the observable; margin of safety is calculated against it
- **buy** — should only execute when margin of safety is adequate
- **risk** — margin of safety is the primary risk management tool for valuation risk
- **thesis** — the thesis should specify the margin of safety at purchase

## Failure Modes
- **Margin of safety calculation on optimistic values** — applying a 30% discount to an optimistic DCF produces the illusion of a margin while actually paying full price for realistic value
- **Margin erosion through averaging down** — buying more as price falls but thesis deteriorates; the margin of safety on total position narrows as value falls faster than price
- **Precision false confidence** — calculating margin of safety to the decimal point from a fundamentally imprecise valuation
- **Ignoring quality variation** — applying the same margin requirement to a Berkshire Hathaway and a distressed retailer; quality affects the required buffer

## Composes Into
- **buy** — buy should require adequate margin of safety
- **investment-thesis** — the thesis documents the margin at purchase
- **value-investing** — the strategy most explicitly built around this structure
- **permanent-capital-loss-avoidance** — the philosophy that margin of safety primarily serves

## uncode.it Analog
**guard** — Margin of safety is a `guard` on the buy operation: entry is only permitted when price is sufficiently below value. Like a `guard` that checks a precondition before allowing execution to proceed, margin of safety is a required condition checked before committing capital. Without the guard, the function (the investment) executes regardless of input quality; with it, only valid inputs (price far enough below value) are accepted.
