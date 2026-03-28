---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: tap
---

# Yield — L0 Investing Primitive

## Primitive
The current income produced by an asset expressed as a percentage of its price; the cash return stream that arrives without requiring a sale.

## Role
Yield is the part of total return that arrives continuously rather than requiring the investor to sell. Dividends, bond coupons, and rental income are all yield — they compound if reinvested, support the investor's living expenses if withdrawn, and provide evidence of the asset's underlying cash-generating capacity. High yield can signal either genuine income productivity (good) or price collapse with unchanged income (distressed). The distinction requires examining whether the income is sustainable, not just its current level.

## Properties
- **Ongoing nature** — yield arrives periodically (quarterly dividends, semi-annual coupons, monthly rent) without any action required beyond holding
- **Compoundability** — if reinvested rather than withdrawn, yield becomes capital that generates further yield and appreciation
- **Inverse price relationship** — if income is fixed (bond coupon), yield rises as price falls and falls as price rises
- **Coverage ratio** — yield is sustainable only if the business earns enough to cover it; payout ratio and coverage ratio are the key sustainability metrics
- **Signal value** — companies that grow dividends signal management confidence in future cash flows; dividend cuts signal deterioration
- **Tax treatment** — qualified dividends, ordinary income, and return of capital are taxed differently; yield's after-tax value depends on its character

## Behavior
```
Given: an asset producing periodic income (dividend, coupon, or rent) at a stated rate
Apply: express income as a percentage of current price
Yield: a percentage representing the annualized current income relative to investment cost
```

## Interactions
- **price** — yield is income/price; falls as price rises, rises as price falls (for fixed income)
- **growth** — total return ≈ yield + growth; dividend growth investing relies on this identity
- **reinvest** — the operation that converts yield into additional capital
- **dividend-growth** — the strategy that selects for sustainable and growing yield
- **return** — yield is one of two components of total return (the other being appreciation)

## Failure Modes
- **Yield chasing** — buying assets solely for high yield without examining sustainability; the highest-yielding assets are often distressed
- **Yield trap** — yield appears high because price has fallen on deteriorating fundamentals; the income will be cut before the investor exits
- **Ignoring total return** — fixating on yield while missing that the capital is being slowly destroyed through business deterioration
- **Tax blindness** — comparing yields across differently taxed asset types without adjusting for after-tax equivalence

## Composes Into
- **return** — one of two components of total return (income + appreciation)
- **dividend-income** — the strategy built primarily around yield and yield growth
- **reinvest** — the operation that converts yield into capital
- **dividend-growth** — the technique of selecting for growing yield as a quality signal

## uncode.it Analog
**tap** — Yield is a tap on the asset's ongoing output: it reads the cash flow stream as it arrives, period by period, without requiring any action. Like a `tap` that observes without modifying state, yield arrives without requiring the investor to sell. The distinction from `price` (which is also a tap) is that price is a point-in-time observation while yield is a continuous stream.
