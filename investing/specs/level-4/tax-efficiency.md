---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: optimize
---

# Tax Efficiency — L4 Investing Primitive

## Primitive
The pattern of structuring investment activities to minimize tax drag on after-tax returns through asset location, holding period management, tax-loss harvesting, and tax-advantaged account utilization.

## Role
Tax is the largest investable expense for most taxable investors. A 10% annual gross return with 2% annual tax drag compounds to dramatically less than the same return with 0.5% tax drag over decades. Tax efficiency is not tax avoidance — it is the deliberate structuring of investment activities to minimize unnecessary tax friction. The key insight is that tax efficiency is a component of return, not separate from it: an investor who earns 10% gross but pays 2% in annual tax is actually earning 8%; an investor who earns 9% gross but pays 0.5% in tax is actually earning 8.5% — the lower-return investor wins after tax.

## Properties
- **Asset location** — holding assets with high tax costs (bonds, REITs, short-term trading) in tax-advantaged accounts and assets with low tax costs (buy-and-hold equities) in taxable accounts
- **Holding period management** — long-term capital gains rates are significantly lower than short-term rates; holding positions for at least a year before selling reduces tax on gains
- **Tax-advantaged utilization** — maximizing contributions to IRAs, 401(k)s, HSAs, and similar accounts where gains compound tax-free or tax-deferred
- **Loss harvesting integration** — realizing losses to offset gains is a core tax efficiency tool
- **Estate planning integration** — long-term investments held until death receive stepped-up basis; the unrealized gain disappears for tax purposes
- **Charitable giving integration** — donating appreciated securities avoids capital gains while still getting the charitable deduction

## Behavior
```
Given: a portfolio with taxable and tax-advantaged accounts, positions with different tax characteristics, and investment activities with different tax treatments
Apply: locate assets to minimize aggregate tax; harvest losses against gains; manage holding periods; maximize tax-advantaged contributions
Yield: after-tax return materially higher than what a tax-unaware investor with identical gross returns achieves
```

## Interactions
- **tax-loss-harvesting** — the primary ongoing technique within tax efficiency
- **return** — tax efficiency improves after-tax return for the same gross return
- **compounding** — tax deferred is capital that compounds; tax efficiency extends compounding
- **sell** — sell decisions must be evaluated for their tax impact
- **tax-management** — the system-level process of which tax efficiency is the guiding principle

## Failure Modes
- **Tax-avoiding non-investment** — refusing to sell a deteriorating position to avoid tax; optimizing taxes at the expense of returns
- **Account location neglect** — putting high-yield bonds in taxable accounts and buy-and-hold equities in tax-advantaged accounts; the opposite of efficient location
- **Short-term trading in taxable accounts** — high-turnover strategies in taxable accounts generate ordinary income rates on short-term gains
- **Wash-sale blindness** — harvesting losses across multiple accounts without coordinating; triggering wash sales by buying in the tax-advantaged account within 30 days

## Composes Into
- **tax-management** — tax efficiency is the principle; tax management is the system
- **portfolio-management** — tax efficiency is integrated into all portfolio management activities
- **reporting-system** — tax efficiency requires accurate tax lot tracking and reporting

## uncode.it Analog
**optimize** — Tax efficiency is `optimize` applied to after-tax return: it finds the minimum-tax path through the space of possible investment activities while maintaining the same economic exposure. Like an optimizer that achieves the desired output at minimum cost, tax efficiency achieves the desired investment exposure at minimum tax cost — without changing the investment thesis.
