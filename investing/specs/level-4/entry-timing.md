---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: when
---

# Entry Timing — L4 Investing Primitive

## Primitive
The pattern of deciding when to initiate a position; for long-horizon investors, timing is less important than business quality and valuation, but a poor entry price permanently reduces return even in good businesses.

## Role
Entry timing is the most overemphasized concern of beginning investors and the most underemphasized by experienced ones. The truth is in between: entry price matters (it sets the margin of safety), but the "right time" to buy a great business at a discount is when you've completed your analysis and the price is below value — not when the chart looks right or the news flow turns positive. Most investors overtrade entry (trying to catch the bottom, waiting for confirmation) and underfocus on the business quality that will dominate 10-year returns. The investor with a 10-year horizon who pays 20% too much for a 15% compounder will still do fine; the investor who buys a mediocre business at the perfect price will not.

## Properties
- **Valuation primacy** — entry timing in fundamental investing is primarily about valuation: buy when price is below value by a sufficient margin; no chart-reading required
- **Opportunity cost awareness** — waiting for a better price while the business compounds upward is a cost; "the right price" may never come for great businesses
- **Margin of safety enforcement** — entry timing is where the margin of safety requirement is enforced; don't buy when the margin is insufficient
- **Staged entry option** — for large positions, entering in stages over 2-4 purchases reduces timing risk; builds the position as the thesis confirms
- **Averaging down discipline** — adding to a position as price falls is appropriate when the thesis is intact and the margin of safety is improving; inappropriate when the thesis is breaking

## Behavior
```
Given: an investment candidate with a valid thesis and a current market price
Apply: compare current price to estimated intrinsic value; initiate the position when margin of safety is adequate; stage entry if position is large
Yield: a position entered at a price that provides adequate margin of safety, initiated at the moment analysis is complete rather than at a market-timing signal
```

## Interactions
- **margin-of-safety** — entry timing enforces the margin of safety requirement
- **buy** — entry timing determines when the buy operation executes
- **dollar-cost-averaging** — staged entry is a structured form of DCA
- **thesis** — entry should follow thesis completion, not precede it
- **due-diligence** — due diligence completion triggers the entry timing decision

## Failure Modes
- **Waiting for permission** — waiting for the stock to move up before buying (confirmation bias); buying after appreciation reduces the margin of safety
- **Bottom fishing** — trying to buy at the exact lowest price; usually results in buying on the way down into a broken thesis
- **Thesis-entry disconnect** — completing analysis, identifying a great opportunity, then waiting for a "better entry" that never comes while the opportunity appreciates
- **Over-averaging down** — continuing to add to a deteriorating position because the price is lower; averaging into a broken thesis accelerates losses

## Composes Into
- **portfolio-construction** — entry timing determines the cost basis of positions in the portfolio
- **investment-thesis** — entry timing is constrained by thesis completeness and margin of safety
- **dollar-cost-averaging** — the systematic entry timing technique

## uncode.it Analog
**when** — Entry timing is `when` applied to the buy operation: `when(margin_of_safety_adequate AND thesis_complete, execute_buy)`. Like a `when` clause that fires a condition-triggered action, entry timing executes the buy operation precisely when the predicate (price sufficiently below value, thesis fully documented) is satisfied — not sooner, not later.
