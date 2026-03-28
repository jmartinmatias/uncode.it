---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: constant
---

# Thesis — L2 Investing Primitive

## Primitive
The specific, falsifiable reason an investment is expected to produce returns; the decision framework for all subsequent hold, add, and exit decisions.

## Role
The thesis is the investor's commitment device: written before purchase, it defines why the investment should work, what would have to be true for it to work, what would prove it wrong, and when to exit. Without a thesis, every market gyration is an invitation to panic or speculate. With a thesis, the investor has a fixed reference point against which to evaluate new information. Price movement is irrelevant to the thesis; business performance is everything.

## Properties
- **Falsifiability** — the thesis must specify conditions under which it is wrong; an unfalsifiable thesis is not a thesis
- **Variant view** — the thesis must express a belief that differs from the market consensus; consensus views produce consensus returns
- **Catalyst identification** — the thesis should specify what event or process will cause price to converge to value
- **Time-boundedness** — the thesis should specify a time horizon over which it is expected to resolve
- **Quantitative grounding** — the thesis should include a valuation anchor: "this business is worth $X; at current price of $Y, margin of safety is Z%"
- **Pre-written requirement** — the thesis must be written before the investment is made; post-hoc rationalization is not a thesis

## Behavior
```
Given: an asset that has passed screening and analysis, with an estimated intrinsic value above current price
Apply: document the specific reason for expected return, the variant view, the catalyst, and the exit conditions
Yield: a written thesis that drives all future hold/add/exit decisions for this position
```

## Interactions
- **buy** — thesis must be documented before buy executes
- **hold** — hold is correct while thesis is intact
- **exit** — exit is triggered when thesis is complete or broken
- **thesis-monitoring** — the ongoing system for tracking whether thesis remains valid
- **investment-thesis** — the L4 pattern that formalizes thesis construction

## Failure Modes
- **Thesis drift** — allowing the thesis to evolve over time to remain consistent with what has happened rather than what was expected; post-hoc rationalization masquerading as thesis update
- **Price-based thesis** — "this stock is going up because it's been going up"; not a thesis
- **Unfalsifiable thesis** — "this company has a great brand and will do well over time"; no conditions under which this is wrong
- **Thesis substitution** — the original thesis is broken, but a new one is constructed to justify holding; the new thesis is almost always weaker

## Composes Into
- **investment-thesis** — the pattern that formalizes how a thesis is constructed
- **thesis-monitoring** — the pattern for tracking thesis over the holding period
- **position** — every position has a thesis as its core element
- **due-diligence** — the process that produces the evidence base for the thesis

## uncode.it Analog
**constant** — A thesis is `constant`: once written before investment, it does not change in response to price movement. Like a `constant` in a program that is set at initialization and referred to throughout execution without modification, the thesis is the fixed reference point that all subsequent decisions consult. The investor who modifies the thesis in response to price movements has turned their constant into a variable — and lost its value as a decision framework.
