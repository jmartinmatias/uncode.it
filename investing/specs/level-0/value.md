---
reviewed: 2026-03-28
level: L0
type: atom
uncode_analog: constant
---

# Value — L0 Investing Primitive

## Primitive
The intrinsic worth of an asset based on the present value of its future cash flows; the anchor around which price oscillates and toward which it converges over long horizons.

## Role
Value is the fundamental reference point of investing. It exists independently of what anyone pays for an asset — a business earning $10M per year is worth roughly ten to fifteen times that amount regardless of what Mr. Market offers to buy it for today. The investor's entire analytical apparatus is directed at estimating this number accurately enough to exploit the gap between it and price. Without the concept of intrinsic value, there is no investing — only speculation about what others will pay.

## Properties
- **Independence from price** — value exists whether or not an active market exists; a private business has value even with no buyers present
- **Estimability** — value can be approximated through cash flow analysis, comparable transactions, and asset-based methods, but never known precisely
- **Stability relative to price** — value changes slowly as business fundamentals change; price can move 30% in a week without any change in value
- **Time-sensitivity** — value is expressed as a present value; the discount rate and growth assumptions are time-dependent
- **Analytical subjectivity** — two competent analysts will estimate different values using the same information; the range of reasonable estimates is itself informative
- **Mean-reversion anchor** — over investment horizons, price gravitates toward value; this is the investor's core belief

## Behavior
```
Given: an asset with a defined future cash flow profile and an appropriate discount rate
Apply: discounting all future cash flows to the present
Yield: a point estimate of intrinsic worth, with a range representing estimation uncertainty
```

## Interactions
- **price** — the observable that value is compared against; the gap is the opportunity
- **margin-of-safety** — the buffer between estimated value and current price; exists when price < value
- **DCF-valuation** — the primary technique for estimating value
- **time** — value is a present-value concept; time horizon affects the estimate significantly
- **growth** — higher future growth increases estimated value; the central driver in growth investing

## Failure Modes
- **Value trap** — an asset appears cheap (low price/value ratio) but value is declining; the investor buys a falling knife
- **Precision overconfidence** — producing a precise DCF estimate ($47.23 per share) that creates false certainty about an inherently uncertain estimate
- **Anchoring to historical value** — assuming current value equals past value when the business has fundamentally changed
- **Circular valuation** — using current market price to back into an implied value that then justifies the price

## Composes Into
- **margin-of-safety** — the gap between this primitive and price
- **valuation** — the structured process of estimating this for a specific asset
- **thesis** — the case for why current price is below this
- **DCF-valuation** — the technique that produces this estimate

## uncode.it Analog
**constant** — Value is the constant of investing: it exists independently of observation, does not change when you look at it, and provides the stable reference point against which all variable inputs (price, sentiment, news) are measured. Like a `constant` in a program, intrinsic value does not respond to market fluctuations — it simply is.
