---
reviewed: 2026-03-28
level: L5
type: strategy
uncode_analog: diff
---

# Long-Short — L5 Trading Primitive

## Primitive
Buy expected outperformers and short expected underperformers; profit from the spread between the two while reducing overall market exposure.

## Role
Long-short is the defining structure of hedge fund equity trading. By holding both long and short positions, the strategy reduces market beta (the short book partially offsets the long book's market exposure) while retaining the ability to profit from both rising and falling individual assets. The edge is in the identification of relative winners and losers — the ability to be right more often on which assets outperform which. Long-short requires managing two complex books simultaneously and is more demanding than long-only, but offers more dimensions of opportunity.

## Properties
- **Partial market hedge** — the short book reduces (but typically does not eliminate) market exposure; 130/30 funds still carry significant beta
- **Two-sided alpha** — the manager earns alpha from both the long book (beating the long benchmark) and the short book (outperforming the short benchmark)
- **Borrow requirement** — short positions require borrowing the security; borrow availability and cost constrain the short book
- **Gross vs. net exposure** — gross exposure (|long| + |short|) determines leverage risk; net exposure (long - short) determines market direction risk
- **Short squeeze risk** — short positions have theoretically unlimited loss potential; short squeezes can force exits at any price

## Behavior
```
Given: a universe of assets with fundamental and quantitative analysis
Apply: identify expected outperformers → long; identify expected underperformers → short
       manage both books for risk, borrow, and factor exposure
       target net exposure appropriate to market regime (e.g., 30-50% net long)
Yield: alpha generated from both sides; reduced market volatility relative to long-only
```

## Interactions
- **market-neutral** — long-short at zero net exposure becomes market-neutral; L/S is the parent strategy
- **hedge** — the short book is a hedge against the long book's market exposure
- **alpha** — two-sided alpha opportunities; both long and short selection matter
- **exposure** — net and gross exposure are the primary risk parameters

## Failure Modes
- **Short squeeze** — heavily shorted positions can be violently squeezed; short book suffers catastrophic loss
- **Factor mismatch** — long book has different factor exposures than short book; the strategy has inadvertent factor bets
- **Borrow recall** — prime broker recalls borrowed shares; forced to cover shorts at market price, often at a loss
- **Beta expansion** — net exposure drifts higher than intended as longs outperform; position management required to maintain target beta

## Composes Into
- **market-neutral** — the zero-net-exposure version of long-short
- **statistical-arbitrage** — long-short applied systematically across many pairs
- **portfolio** — long-short produces a two-sided portfolio requiring sophisticated portfolio management

## uncode.it Analog
**diff** — Long-short is the diff strategy: it profits from the difference between the long book and the short book, not from the absolute direction of either. Just as diff computes the delta between two states, long-short is positioned on the delta between the expected performance of two sets of assets — long those expected to appreciate relatively more, short those expected to appreciate relatively less.
