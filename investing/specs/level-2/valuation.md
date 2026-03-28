---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: reduce
---

# Valuation — L2 Investing Primitive

## Primitive
The quantitative estimate of an asset's intrinsic value produced by applying a specific valuation method to a specific set of inputs; the output of the value operation.

## Role
Valuation is what the value operation produces: a structured estimate of intrinsic worth with explicit assumptions, method, and range. A valuation is not a fact — it is a model output that is only as good as its inputs and assumptions. The discipline of valuation is to make all assumptions explicit, to test the sensitivity of the output to each key assumption, and to express the result as a range rather than a point estimate. A well-constructed valuation is also a falsification device: when actual results deviate from the assumptions, the investor knows whether the deviation matters for the thesis.

## Properties
- **Method explicitness** — valuation specifies which method was used (DCF, comparables, asset-based) and why it is appropriate for this asset
- **Assumption documentation** — key assumptions (growth rate, discount rate, terminal multiple) are documented so they can be tested against actual results
- **Sensitivity analysis** — the valuation includes scenarios showing how the output changes under different assumptions
- **Range output** — a single number (intrinsic value = $47.23) is false precision; the output should be a range ($40–$55) based on scenario analysis
- **Comparability** — valuation is compared against current price to determine margin of safety
- **Temporal validity** — a valuation built on one year's assumptions may be stale; valuations must be refreshed as information changes

## Behavior
```
Given: an asset with a financial history, competitive position, and market context
Apply: a valuation method with documented assumptions to produce an estimate of intrinsic value
Yield: an intrinsic value range with explicit assumptions, sensitivity analysis, and comparison to current price
```

## Interactions
- **value** (L0) — the thing being estimated
- **DCF-valuation** — the primary technique that produces this structure
- **comparable-analysis** — alternative technique that produces this structure
- **margin-of-safety** — calculated as (valuation - price) / valuation
- **thesis** — the valuation grounds the quantitative component of the thesis

## Failure Modes
- **Single-method reliance** — using only DCF without checking against comparable transactions; methods should triangulate
- **Circular reasoning** — using current price as an input to the valuation that then validates the current price
- **Stale valuation** — applying a valuation built on outdated assumptions without refreshing for new information
- **Terminal value dominance** — in a DCF, terminal value often represents 60–80% of total value; the precision of the nearer-term cash flow projections masks uncertainty in the most important number

## Composes Into
- **margin-of-safety** — the gap between valuation and price
- **investment-thesis** — valuation is the quantitative core of the thesis
- **due-diligence** — valuation is a key output of due diligence

## uncode.it Analog
**reduce** — Valuation is `reduce` applied to the future: it takes the sequence of all future cash flows (conceptually an infinite stream) and folds them into a single present value using the discount function as the combining operation. Like `reduce(cashflows, 0, discount_fn)` that compresses a list into a single number, valuation compresses the entire uncertain future into an estimated current worth.
