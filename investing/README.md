# uninvest.it — Universal Investing Primitive Library

uninvest.it is a universal library of investing primitives. Where trading maps short-term market participation, investing maps long-term capital allocation — the art of buying pieces of businesses and waiting for their intrinsic value to compound.

This is not a portfolio of recommendations. It is a knowledge system.

## What uninvest.it is

Every investment decision ever made is a composition of a small set of universal primitives. A Buffett stock pick and an index fund purchase and a venture bet and a real estate acquisition — different assets, different time horizons, different philosophies — but the same underlying operations: capital allocated against a thesis, value estimated against price, risk bounded by a margin of safety, and time allowed to work through compounding.

uninvest.it names and specifies those primitives precisely. Each one has a definition, properties, failure modes, and a set of things it composes into. Together, 85 primitives at 10 levels describe the complete space of investing reasoning.

## The fundamental distinction from trading

Trading seeks profit from price movement over short horizons. Investing seeks returns from value creation over long horizons. The investor's edge is patience and analysis, not speed and execution. Time is the investor's primary resource — not information latency.

This distinction is not merely semantic. It drives everything:
- **Risk** means something different. For the trader, risk is volatility. For the investor, risk is permanent capital loss.
- **Price** means something different. For the trader, price is the signal. For the investor, price is what you pay; value is what you get.
- **Hold** is the hardest operation in investing and the most important. The trader who holds too long fails. The investor who holds too short fails.

## All investing is composition

DCF valuation is `reduce` — future cash flows folded into a present value through a discount rate. Compounding is `loop` where the output of each period feeds back as input to the next. A margin of safety is a `guard` — do not proceed unless price is sufficiently below value. Dollar-cost-averaging is a `scheduler` executing `buy` at fixed intervals, capturing average cost over time. Diversification is `split` applied to capital, `join` applied to returns.

The primitive structure reveals why certain strategies work and others fail. Index investing works because it eliminates the `analyze` and `size` operations that most investors execute poorly, while fully capturing `compounding`. Venture capital works because it accepts high failure rates at the position level in exchange for power-law returns at the portfolio level — the `portfolio` structure absorbs what would be catastrophic `drawdown` at the position level.

## Level structure

| Level | Type | Count | Description |
|-------|------|-------|-------------|
| L0 | Atoms | 12 | Irreducible fundamentals. All investing reasoning rests on these. |
| L1 | Operations | 13 | What investors DO with capital and assets. |
| L2 | Structures | 10 | Things that emerge from operations. The investor's working state. |
| L3 | Techniques | 10 | Systematic methods with defined contracts. |
| L4 | Patterns | 8 | Recognizable multi-step investing workflows. |
| L5 | Strategies | 7 | Complete, philosophically coherent approaches to investing. |
| L6 | Systems | 7 | Institutional-grade processes for ongoing portfolio management. |
| L7 | Frameworks | 7 | Theoretical models that explain how markets and returns work. |
| L8 | Evolution | 6 | How investing practices and markets change over time. |
| L9 | Philosophies | 5 | The meta-level. Why investing exists and what it requires. |

**Total: 85 primitives.**

## Relationship to uncode.it

Every investing primitive has a structural analog in uncode.it. The relationships are not metaphors — they are isomorphisms. The same logical structure that describes a `loop` in computation describes `compounding` in investing. The same structure that describes a `guard` describes a `margin-of-safety`. Understanding the analog deepens both disciplines.

The key difference: computation operates in deterministic space; investing operates in probabilistic space with adversarial actors and incomplete information. This is why failure modes matter as much as success paths — and why the epistemology of investing is more demanding than the epistemology of code.
