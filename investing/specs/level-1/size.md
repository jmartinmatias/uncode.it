---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: ratio
---

# Size — L1 Investing Primitive

## Primitive
Determine what proportion of portfolio capital to allocate to a specific position, balancing conviction and potential return against risk and portfolio-level impact.

## Role
Position sizing is where conviction meets capital. An investor who has done excellent analysis and identified a great opportunity but allocates only 0.5% of the portfolio to it will not materially benefit from being right. An investor who allocates 40% to a single high-conviction idea faces permanent impairment if wrong. Sizing is the translation of analytical conviction into portfolio economics — and it is the operation most investors execute worst, typically allocating too little to their best ideas and too much to mediocre ones.

## Properties
- **Conviction proportionality** — position size should be proportional to both conviction and opportunity magnitude; more for higher conviction and larger margin of safety
- **Portfolio-level thinking** — size is a portfolio-level decision, not a position-level one; the 5th position interacts with the first four
- **Risk weighting** — higher-risk positions should be smaller regardless of conviction; the asymmetry of loss justifies conservative sizing even on high-conviction ideas
- **Kelly criterion guidance** — the Kelly formula provides a mathematical framework for optimal sizing; in practice, half-Kelly is safer due to estimation error
- **Liquidity constraint** — position size must be achievable without moving the market; large positions in illiquid stocks cannot be sized at theoretical optimal
- **Scaling flexibility** — positions can be initiated small and added to as the thesis confirms; not all capital needs to be deployed at inception

## Behavior
```
Given: an asset with estimated conviction level (0-100%), estimated return, and estimated probability of success
Apply: position size = f(conviction, expected return, risk, portfolio correlations) — typically bounded by both conviction and maximum position policy
Yield: a percentage of portfolio capital to allocate to this position, integrated with portfolio-level risk and correlation
```

## Interactions
- **allocate** — size determines individual position allocation within the total portfolio allocation
- **conviction-sizing** — the pattern of scaling size to conviction
- **risk** — larger positions amplify both return and risk; sizing is the primary risk management tool
- **portfolio-construction** — sizing decisions aggregate to portfolio construction outcomes
- **capital** — sizing depletes capital pool; sum of all position sizes must not exceed 100%

## Failure Modes
- **Underweighting best ideas** — allocating 1-2% to high-conviction ideas out of caution; the outcome barely moves the portfolio needle even when right
- **Overconcentration from complacency** — letting a position grow to 30-40% through appreciation without deliberate assessment of the concentration
- **Equal weighting as a default** — sizing all positions equally regardless of conviction or risk; lazy sizing destroys the value of analytical differentiation
- **Kelly overconfidence** — using the full Kelly fraction with optimistic probability estimates; the formula is highly sensitive to input errors

## Composes Into
- **conviction-sizing** — the pattern of sizing to conviction
- **portfolio-construction** — aggregate sizing decisions define portfolio construction
- **portfolio-management** — size is monitored and adjusted over time
- **risk-monitoring** — position sizes are a key input to portfolio risk measurement

## uncode.it Analog
**ratio** — Size is `ratio`: it expresses position weight as a proportion of the whole portfolio. Like `ratio(part, total)` that computes the proportional relationship between a component and its containing set, size computes the proportional capital commitment to each position relative to total portfolio capital — and ensures the ratios sum to a sensible whole.
