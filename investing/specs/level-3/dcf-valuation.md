---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: reduce
---

# DCF Valuation — L3 Investing Primitive

## Primitive
Discounted Cash Flow valuation: project an asset's future free cash flows over an explicit horizon, estimate a terminal value, and discount all flows to the present using a risk-adjusted discount rate.

## Role
DCF is theoretically the correct valuation method for any asset that produces cash flows. It forces the analyst to make all assumptions explicit — growth rates, margins, capital requirements, discount rate, terminal value — rather than borrowing them implicitly from market multiples. The discipline of building a DCF is as valuable as the output: it forces clear thinking about the business's economics and the key variables that drive value. The output is a range of intrinsic value estimates, not a point.

## Properties
- **Explicit assumptions** — every value driver (revenue growth, operating margin, capex intensity, working capital) is stated explicitly and can be debated
- **Time-staged** — near-term cash flows (years 1-5) are projected in detail; medium-term (years 6-10) are extrapolated; terminal value handles the rest
- **Terminal value dominance** — in growth businesses, terminal value often represents 60-80% of total estimated value; the most important and most uncertain number
- **Discount rate sensitivity** — a 1% change in the discount rate can change estimated value by 15-25%; discount rate selection is a key judgment
- **Sensitivity analysis requirement** — the output must include bull/base/bear scenarios showing how value changes with assumptions
- **Circular reference risk** — discount rate (WACC) depends on market values that depend on the valuation; must be resolved iteratively

## Behavior
```
Given: revenue projections, margin assumptions, reinvestment requirements, discount rate, terminal growth rate
Apply: project free cash flow each period; estimate terminal value as FCF_terminal × (1/(r-g)); discount all flows to present
Yield: estimated intrinsic value range under different assumption scenarios, with explicit sensitivity to terminal assumptions
```

## Interactions
- **value** (L0) — DCF produces the estimate of intrinsic value
- **valuation** (L2) — DCF is the primary technique that produces the valuation structure
- **growth** — growth rate is the most sensitive DCF input
- **risk** — discount rate reflects the risk of the business; higher risk = higher discount rate = lower value
- **margin-of-safety** — DCF output compared to price determines margin of safety

## Failure Modes
- **GIGO** — optimistic growth assumptions produce high values; the analyst who wants to own an asset will find a DCF that justifies it
- **Terminal value fantasy** — assuming high growth rates persist indefinitely into terminal value; terminal growth rate must converge to GDP or inflation eventually
- **Precision illusion** — the 5-decimal output of a DCF model creates false confidence; the model is only as good as its assumptions
- **Ignoring qualitative factors** — building a perfect DCF for a business whose competitive moat is not understood

## Composes Into
- **due-diligence** — DCF is a key analytical output of due diligence
- **investment-thesis** — DCF output grounds the thesis's quantitative component
- **value-investing** — the primary analytical technique of value investing
- **fundamental-analysis** — DCF integrates the quantitative and qualitative assessment

## uncode.it Analog
**reduce** — DCF is `reduce` applied to time: it folds the stream of all future cash flows into a single present value using the discount function as the accumulator. `reduce([CF1, CF2, ..., CF_n, TV], 0, (acc, cf, t) => acc + cf/(1+r)^t)`. Like `reduce`, the result depends entirely on the function applied (discount rate) and the initial values (cash flow projections) — change the inputs, change the output.
