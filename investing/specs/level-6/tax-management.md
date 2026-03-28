---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: garbage-collector
---

# Tax Management — L6 Investing Primitive

## Primitive
The ongoing optimization of after-tax returns through asset location, tax-loss harvesting, holding period management, and tax-advantaged account utilization; a parallel system that runs alongside investment management.

## Role
Tax management is the silent return enhancer. For taxable investors, taxes are typically the largest single cost — larger than fees, larger than transaction costs, larger than management overhead. A systematic tax management system running alongside the investment process captures tax-loss harvesting opportunities, optimizes asset location, manages holding periods to qualify for long-term rates, and ensures that investment decisions are evaluated on an after-tax basis. The investor who ignores taxes is managing to the wrong objective function.

## Properties
- **After-tax objective** — all investment decisions are evaluated on an after-tax basis; pre-tax returns are an input, not the output
- **Parallel operation** — tax management runs continuously alongside investment management; it does not replace investment decisions but informs them
- **Account structure** — manages the allocation of assets across taxable, tax-deferred, and tax-exempt accounts to minimize total tax drag
- **Harvest calendar** — monitors loss positions throughout the year for harvesting opportunities, especially in market dislocations
- **Holding period tracking** — tracks days held for each position to determine when short-term gains become long-term gains
- **Estate integration** — long-run tax management considers the stepped-up basis at death; some positions are held indefinitely for this reason

## Behavior
```
Given: a portfolio in taxable and tax-advantaged accounts with positions at various gain/loss levels
Apply: harvest losses against gains; optimize asset location; manage holding periods; maximize tax-advantaged contributions
Yield: after-tax returns materially exceeding what a tax-unaware investor achieves on the same gross returns
```

## Interactions
- **tax-loss-harvesting** — the primary ongoing operation within tax management
- **tax-efficiency** — the pattern; tax management is the system
- **sell** — sell decisions are evaluated for tax impact before execution
- **portfolio-management** — tax management is integrated into all portfolio management decisions
- **reporting-system** — tax management requires accurate tax lot reporting

## Failure Modes
- **Tax overriding investment judgment** — refusing to make good investment decisions because of tax consequences; taxes are a cost, not a veto
- **Wash-sale cascades** — harvesting losses in one account while inadvertently triggering wash sales by buying in another account within 30 days
- **Complexity tax** — building such a complex tax management system that the administrative burden exceeds the tax savings
- **Year-end only focus** — treating tax management as a December activity; the best opportunities arise throughout the year during market dislocations

## Composes Into
- **portfolio-management** — tax management is integrated into portfolio management
- **reporting-system** — tax reporting is a key function of the reporting system

## uncode.it Analog
**garbage-collector** — Tax management is a `garbage-collector` for the investment process: like a GC that periodically reclaims unused memory (losses) and optimizes memory allocation (asset location) to keep the system running efficiently, tax management periodically reclaims tax value from losses and optimizes the allocation of assets across account types to minimize tax drag on the compounding engine.
