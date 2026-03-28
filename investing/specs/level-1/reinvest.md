---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: loop
---

# Reinvest — L1 Investing Primitive

## Primitive
Use income received from an asset (dividends, coupons, rent) to purchase additional assets rather than withdrawing it as consumption; the operational mechanism of compounding.

## Role
Reinvest is the action that activates compounding. Without reinvestment, income received is consumed and the capital base remains static; with reinvestment, income becomes capital that generates further income. The difference between a reinvesting portfolio and a withdrawing portfolio compounds dramatically over time — at 8% return, a portfolio with all income reinvested grows to roughly 10x after 30 years, while a portfolio with income withdrawn grows to only 1x real. Reinvest is the single most high-leverage operational decision for the long-horizon investor.

## Properties
- **Automatic availability** — dividend reinvestment plans (DRIPs) automate reinvest; the choice not to reinvest must be deliberate
- **Dollar-cost-averaging effect** — reinvesting at regular intervals naturally buys more shares when prices are low and fewer when prices are high
- **Tax interaction** — reinvested dividends are taxable in the year received even though the cash is not taken; this is the tax cost of automatic reinvestment
- **Asset selection** — reinvested income can go back into the same asset or be reallocated; reallocation is an opportunity to rebalance
- **Compounding acceleration** — reinvest is the rate-setter of compounding; consistent reinvestment is the difference between linear and exponential wealth growth

## Behavior
```
Given: income received from an asset (dividend, coupon, or rental income)
Apply: purchase additional units of the asset or reallocate to other portfolio positions
Yield: increased capital base that earns returns in subsequent periods, activating the compounding loop
```

## Interactions
- **compounding** — reinvest is the operational activation of compounding; no reinvest means no compound
- **yield** — income from yield is the source of reinvestable cash
- **compound** — the operation that reinvest feeds; they are the same loop from different perspectives
- **tax-efficiency** — reinvested dividends trigger taxable events; tax-advantaged accounts eliminate this friction
- **portfolio-management** — reinvestment decisions are a component of ongoing portfolio management

## Failure Modes
- **Premature withdrawal** — taking income as consumption during the accumulation phase; the most common compounding interruption
- **Mindless reinvestment** — automatically reinvesting into an asset whose thesis has deteriorated; use reinvestment as an opportunity to assess
- **Tax-year surprise** — reinvesting dividends automatically while forgetting the tax bill in April; cash flow management for tax payments
- **Reinvesting into overvalued positions** — using dividends to buy more of an asset trading significantly above intrinsic value

## Composes Into
- **compound** — reinvest is the operational component; compound is the accumulative result
- **dollar-cost-averaging** — reinvesting on a schedule creates DCA effect
- **dividend-growth** — reinvesting growing dividends compounds both yield and capital
- **compounding** (L9) — the philosophy that reinvest enables

## uncode.it Analog
**loop** — Reinvest is `loop` applied at the income level: each period's income becomes the input to the next period's capital base, which generates the next period's income, which is reinvested — repeating indefinitely. Like a `loop` that feeds its output back as its next input, reinvest is the mechanism that converts the linear accumulation of income into exponential growth of capital.
