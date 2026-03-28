---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: filter
---

# Sell — L1 Investing Primitive

## Primitive
Exchange an asset for capital, realizing either a gain or loss; removes or reduces a position and crystallizes the investment outcome.

## Role
Sell is the terminal operation: it converts paper gains or losses into actual returns. In investing, the rule for when to sell is simpler than most investors make it: sell when the thesis is complete (price has reached or exceeded intrinsic value), when the thesis is broken (the reason you bought no longer holds), or when a clearly superior opportunity exists that justifies the friction of exit. Sell decisions should be driven by thesis logic, not price movement. "It's down, I should sell to cut losses" and "it's up, I should sell to lock in gains" are both thesis-blind.

## Properties
- **Return crystallization** — sell converts unrealized return into realized return; this is the event that matters for taxation
- **Thesis completion** — the appropriate trigger for sell is thesis resolution, not price movement
- **Cost basis reference** — sell is measured against cost basis to determine gain/loss and tax treatment
- **Market impact** — large positions in illiquid markets may not be fully sellable at the observed price; execution risk is real
- **Tax trigger** — sell triggers capital gains tax on realized gains; holding defers this tax, which is a compounding benefit
- **Friction** — bid-ask spread, market impact, and taxes make every sell costlier than it appears

## Behavior
```
Given: a position with a defined thesis and current market price
Apply: exchange position for cash at market price, recording realized gain/loss against cost basis
Yield: cash returned to capital pool, position closed or reduced, tax event triggered on gains
```

## Interactions
- **thesis** — sell when thesis is complete or broken; not when price falls or rises
- **capital** — sell returns capital to the pool for redeployment
- **tax-efficiency** — sell triggers taxes; timing and structure affect after-tax outcome
- **exit** — the pattern that encompasses sell with decision logic for thesis completion
- **liquidity** — determines the terms on which sell executes

## Failure Modes
- **Panic selling** — selling during price decline when thesis remains intact; crystallizes permanent loss from temporary dislocation
- **Profit locking** — selling because the price is up; may exit a great compounder far too early
- **Thesis blindness** — holding through thesis deterioration because price has also fallen; "it's down 30%, I'm not selling at these prices"
- **Tax-motivated holding** — refusing to sell a deteriorating position to avoid tax; optimizing for tax at the expense of return

## Composes Into
- **exit** — the pattern that governs when and how sell is applied
- **tax-loss-harvesting** — strategic sell to realize losses for tax benefit
- **rebalance** — sells winners to restore target portfolio weights
- **portfolio-management** — ongoing process that includes sell decisions

## uncode.it Analog
**filter** — Sell is `filter` applied to the portfolio: it removes an asset from the portfolio state based on a predicate (thesis complete, thesis broken, better opportunity exists). Like `filter`, which takes a collection and a predicate and returns only elements satisfying the predicate, sell removes the asset whose continued presence is no longer justified by the thesis condition.
