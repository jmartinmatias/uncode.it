---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: optimize
---

# Tax-Loss Harvesting — L3 Investing Primitive

## Primitive
Realize investment losses to offset capital gains for tax purposes while maintaining equivalent market exposure through similar (but not identical) replacement assets; converts paper losses into tax assets without abandoning the investment thesis.

## Role
Tax-loss harvesting is pure engineering: it creates tax value from unrealized losses without changing the portfolio's economic exposure. When a position is down, selling it and immediately buying a similar (but legally distinct to avoid wash-sale rules) asset converts the paper loss into a tax deduction while maintaining market exposure. The tax savings are reinvested, increasing the capital base. Over a long investing career in a taxable account, systematic tax-loss harvesting can add 0.5-1.5% annually to after-tax returns — meaningful compounding advantage.

## Properties
- **Tax value creation** — realized losses offset capital gains, reducing tax owed; this is pure value creation from a tax perspective
- **Economic continuity** — the replacement asset maintains approximately the same risk/return exposure; the investor is not changing their economic position, only their tax position
- **Wash-sale rule compliance** — US tax law prohibits repurchasing the "substantially identical" asset within 30 days; the replacement must be similar but distinct
- **Timing flexibility** — harvesting is most valuable when combined with large taxable gains from other positions; loss harvesting against 0% gains provides minimal value
- **Carry-forward accumulation** — losses in excess of current gains carry forward indefinitely; harvesting builds a tax asset that reduces future tax bills
- **Cost basis effect** — harvesting resets the cost basis of the position to the current (lower) price; future recovery from the new basis is taxable at the exit

## Behavior
```
Given: a position with an unrealized loss and a tax situation with capital gains to offset
Apply: sell the position, immediately purchase a similar asset, document the realized loss for tax purposes
Yield: a realized tax loss that offsets capital gains, while maintaining equivalent market exposure through the replacement position
```

## Interactions
- **sell** — harvesting requires executing a sell to realize the loss
- **buy** — immediately followed by a buy of the replacement asset
- **tax-efficiency** — harvesting is the primary tax-efficiency technique in the accumulation phase
- **portfolio-management** — harvesting is a component of systematic portfolio management
- **tax-management** — the system-level process of which harvesting is a key technique

## Failure Modes
- **Wash-sale violation** — repurchasing a substantially identical asset within 30 days; the loss is disallowed and added to the new position's basis
- **Tracking error creep** — after many rounds of harvesting, the portfolio's replacement assets may deviate substantially from the original investment thesis
- **Overtrading** — excessive harvesting that generates transaction costs and tracking error that exceed the tax benefit
- **Ignoring state taxes** — federal loss harvesting analysis may not account for state tax treatment, which varies significantly

## Composes Into
- **tax-management** — harvesting is the primary ongoing technique within tax management
- **portfolio-management** — harvesting decisions are integrated into portfolio management
- **tax-efficiency** — the pattern that harvesting serves

## uncode.it Analog
**optimize** — Tax-loss harvesting is `optimize` applied to the after-tax return: it finds and executes the tax-optimal path (realize losses, maintain exposure) that produces the same economic result (market exposure) at lower tax cost. Like an `optimize` function that finds the minimum-cost path to a desired output, harvesting finds the minimum-tax path to the desired portfolio exposure.
