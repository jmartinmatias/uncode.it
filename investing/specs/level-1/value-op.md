---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: reduce
---

# Value (Operation) — L1 Investing Primitive

## Primitive
Estimate the intrinsic worth of an asset by compressing all future cash flows into a single present-value figure; the central analytical operation of fundamental investing.

## Role
Valuing an asset is the analytical operation that separates investing from gambling. It requires forming a view about the future — what the business will earn, at what rate, for how long, and what discount rate appropriately reflects the risk of being wrong. The output is an estimate, not a truth; the quality of the estimate depends on the quality of the inputs and the analyst's judgment about competitive dynamics, management ability, and market structure. Doing this operation well and consistently is what creates the information edge that enables excess returns.

## Properties
- **Forward-looking** — valuation estimates future cash flows, not historical ones; historical financials are inputs, not outputs
- **Uncertainty-laden** — terminal value (what the business is worth at the end of the projection period) drives most of the DCF value estimate; it is the most uncertain input
- **Method plurality** — DCF, comparables, asset-based methods, sum-of-the-parts; each illuminates different aspects of value
- **Assumption sensitivity** — small changes in growth rate or discount rate produce large changes in estimated value; sensitivity analysis is mandatory
- **Output is a range** — a point estimate of intrinsic value is false precision; the output should be a range reflecting estimation uncertainty
- **Iterative refinement** — as new information arrives (earnings reports, competitive developments), the valuation should be updated

## Behavior
```
Given: an asset's financial history, competitive position, and management quality
Apply: project future cash flows over an explicit period, estimate terminal value, discount to present at appropriate rate
Yield: an estimated range of intrinsic value, with a central estimate and explicit assumptions
```

## Interactions
- **value** (L0) — the thing being estimated; this operation produces the estimate
- **DCF-valuation** — the primary technique that implements this operation
- **comparable-analysis** — alternative technique for implementing this operation using market prices
- **thesis** — the valuation determines whether price is below value, which grounds the thesis
- **margin-of-safety** — the gap between the valuation result and current price

## Failure Modes
- **Garbage in, garbage out** — optimistic assumptions produce optimistic valuations; the analyst who wants to own an asset will find assumptions that justify it
- **Precision theater** — producing a 5-decimal-place DCF output that implies precision the model cannot possibly achieve
- **Anchoring to current price** — reverse-engineering assumptions to make the valuation confirm the current price rather than challenging it
- **Ignoring qualitative factors** — quantifying everything quantifiable while ignoring competitive moat, management quality, and industry structure

## Composes Into
- **DCF-valuation** — the primary technique that implements this operation
- **comparable-analysis** — alternative implementation using market comparables
- **thesis** — valuation output grounds the investment case
- **due-diligence** — valuation is a key output of due diligence

## uncode.it Analog
**reduce** — Valuing is `reduce` applied to time: it takes the sequence of all future cash flows (an infinite list weighted by probability) and folds them into a single present value using the discount rate as the combining function. Like `reduce(list, initial, fn)` that compresses a collection into a single value, valuation compresses the entire future into a single number — the intrinsic worth today.
