---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: result
---

# Return — L0 Investing Primitive

## Primitive
The gain produced by a capital allocation over a period, expressed as price appreciation plus income relative to capital deployed; the Ok outcome of the investment.

## Role
Return is the purpose of investing and the measure of its success. It has two components — capital appreciation (price goes up) and income (dividends, coupons, rent) — and must be evaluated on an after-tax, after-fee basis over a meaningful time horizon. Return is not just the nominal number; real return (after inflation) is what actually matters for purchasing power preservation and growth. Return is also always relative: outperforming inflation is good; outperforming a simple index fund is the relevant bar for any active strategy.

## Properties
- **Dual components** — income (cash received) plus appreciation (price change); total return includes both
- **Compounding dependency** — return only compounds if income is reinvested; the difference between reinvesting and withdrawing is enormous over long periods
- **After-tax reality** — pre-tax return overstates what the investor actually keeps; tax efficiency is a component of return engineering
- **Benchmark relativity** — absolute return is less informative than return relative to what was available at equivalent risk
- **Geometric mean importance** — the return that matters for wealth building is the geometric mean (the growth rate of a dollar invested), not the arithmetic mean
- **Volatility drag** — higher volatility produces lower geometric mean return for the same arithmetic mean; volatility destroys compound return

## Behavior
```
Given: capital allocated to an asset at a starting price with an income stream
Apply: hold for a period during which price changes and income is received (and optionally reinvested)
Yield: total return = (ending price - starting price + income received) / starting price
```

## Interactions
- **risk** — the tradeoff that defines all investing; higher expected return comes from bearing risk
- **compounding** — the mechanism by which return compounds into wealth over time
- **benchmark** — the reference against which return is evaluated
- **time** — return compounds with time; short-period returns are misleading
- **capital** — return grows capital; capital generates future return

## Failure Modes
- **Nominal return focus** — reporting 10% return during 8% inflation; real return is only 2%
- **Gross return reporting** — ignoring fees and taxes; a 10% gross return with 2% fees and 2% tax drag is a 6% net return
- **Short-period measurement** — evaluating strategy quality on 1–2 year returns; randomness dominates at short horizons
- **Absolute return fetishism** — optimizing for absolute return without regard to benchmark or risk; a 15% return in a 25% benchmark year is failure
- **Single-period extrapolation** — assuming past return rates will continue without examining whether the conditions that produced them persist

## Composes Into
- **compounding** — return reinvested becomes capital that earns further return
- **benchmark** — return is evaluated relative to benchmark return
- **performance-attribution** — return decomposed into its sources
- **portfolio** — the aggregate return of all positions

## uncode.it Analog
**result Ok** — Return is the `Ok` variant of the investment result: the successful path through the investment. Like `Ok(value)`, it carries the actual economic gain. The investor's entire process is structured to maximize the probability and magnitude of `Ok` outcomes while limiting the probability and severity of `Err` (loss) outcomes.
