---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: evolver
---

# Dividend Growth — L3 Investing Primitive

## Primitive
Invest in companies with a track record of growing dividends; uses yield + dividend growth rate as a proxy for total return, with growing dividends as a quality and durability signal.

## Role
Dividend growth investing uses a business's willingness and ability to grow its dividend payment as a proxy for business quality and management confidence. A company that has grown its dividend for 20 consecutive years has demonstrated earnings durability, capital discipline, and management commitment to shareholder returns across multiple recessions and business cycles. The dividend growth investor earns total return through two components: the current yield (income today) and the growth rate (income compounding over time). A 3% yield growing at 8% annually doubles the income in 9 years and eventually dominates total return.

## Properties
- **Quality proxy** — sustainable dividend growth requires durable earnings; companies that cannot sustain and grow dividends reveal business quality problems
- **Payout sustainability** — dividend growth investing requires monitoring payout ratios; dividends consuming more than 70-80% of earnings are at risk
- **Yield-on-cost compounding** — over time, dividends grow while the original cost basis is fixed; a 3% initial yield growing at 8% becomes a 13% yield-on-cost in 20 years
- **Total return identity** — total return ≈ dividend yield + dividend growth rate; this identity holds approximately over long periods
- **Sector concentration risk** — dividend-paying companies concentrate in certain sectors (utilities, consumer staples, financials, healthcare); may create sector bias
- **Dividend cut detection** — the primary risk signal in dividend growth investing is deterioration in dividend coverage; monitoring payout ratios and earnings trends is critical

## Behavior
```
Given: a universe of dividend-paying companies
Apply: filter for growing dividend history (5+ years, 10+ years), sustainable payout ratios, and quality business characteristics; value using yield + growth framework
Yield: a portfolio of income-growing investments where total return is dominated by compounding income rather than price appreciation
```

## Interactions
- **yield** — current income; the starting yield is the baseline for dividend growth investing
- **growth** — dividend growth rate is the compounding engine
- **reinvest** — reinvesting growing dividends compounds return dramatically over time
- **quality** — dividend growth is a quality screen; low-quality businesses cannot sustain growing dividends
- **dividend-income** — dividend growth is the technique; dividend income is the broader strategy

## Failure Modes
- **Dividend trap** — buying a high-yield stock whose dividend will be cut; a 10% yield that becomes 0% is a loss, not income
- **Yield chasing** — selecting for high current yield without examining growth; a 6% yield that grows at 2% underperforms a 3% yield growing at 10%
- **Ignoring business quality** — buying dividend growers without examining whether the underlying business can sustain the growth
- **Sector concentration** — building a dividend growth portfolio that is heavily concentrated in defensives, creating sensitivity to interest rate changes

## Composes Into
- **dividend-income** — dividend growth is the technique; the strategy is built around this technique
- **yield** — dividend growth technique selects for growing yield
- **reinvest** — reinvesting growing dividends is the compounding mechanism

## uncode.it Analog
**evolver** — Dividend growth is `evolver` applied to income: each period's income is larger than the last, operating on a growing base. The dividend grows by its growth rate each year, just as an `evolver` produces an improved state each iteration. The investor who holds a dividend grower for 20 years experiences an income stream that `evolves` dramatically upward from the starting yield.
