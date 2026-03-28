---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: filter
---

# Factor Investing — L3 Investing Primitive

## Primitive
Systematically tilt a portfolio toward assets with characteristics — factors — historically associated with excess returns: value (cheap), quality (profitable), momentum (rising), size (small-cap), and low volatility.

## Role
Factor investing bridges passive and active approaches: it is rules-based (no individual security judgment) but not market-cap-weighted (active factor tilts). The intellectual foundation is Fama-French and its extensions: certain cross-sectional characteristics of stocks predict future returns with statistical reliability over long periods. The practitioner tilts toward those characteristics, accepting that the premium may be earned through painful periods of underperformance. Factor investing is honest about where its edge comes from: systematic exposure to compensated risk premia.

## Properties
- **Evidence-based** — factor premia are documented across multiple time periods, geographies, and asset classes; they are not data-mined artifacts of a single sample
- **Implementation sensitivity** — the same factor can be constructed in many ways; the implementation details (how value is measured, how momentum is calculated) materially affect returns
- **Cyclicality** — factor premia go through multi-year periods of underperformance; the value premium has had 5-10 year droughts; patience is required
- **Crowding risk** — as more capital chases documented factor premia, the premia may compress; the past premium was earned before the factor was well-known
- **Multi-factor integration** — combining factors with low correlation to each other (value + momentum, quality + value) improves the return/risk profile
- **Cost consciousness** — factor investing must be implemented cost-effectively; high turnover (momentum) incurs more transaction cost than low turnover (quality)

## Behavior
```
Given: a starting universe of assets
Apply: score each asset on desired factors (value score, quality score, momentum score); weight toward high-scoring assets
Yield: a factor-tilted portfolio that overweights assets with characteristics historically associated with excess returns
```

## Interactions
- **screen** — factor investing begins with systematic screening by factor scores
- **modern-portfolio-theory** — factor models extend MPT to explain cross-sectional return variation
- **factor-models** — the theoretical framework that explains what factors are and why they persist
- **index-investing** — factor investing is a systematic alternative to pure market-cap indexing
- **portfolio-construction** — factor tilts are applied at the portfolio construction level

## Failure Modes
- **Factor timing** — switching between factors based on recent performance; the factors with worst recent returns often have the best forward expected returns
- **Factor definition slippage** — using a value measure that doesn't capture what makes cheap stocks outperform; implementation matters as much as the factor concept
- **Crowding blindness** — investing in a factor without monitoring how crowded the trade has become
- **Overfitting** — "discovering" factors that worked in the historical sample but reflect data mining rather than economic intuition

## Composes Into
- **portfolio-construction** — factor tilts shape portfolio-level characteristics
- **factor-models** — factor investing implements the factor models theoretically
- **index-investing** — smart-beta products extend index investing with factor tilts
- **research-process** — factor screens are one input to the research process

## uncode.it Analog
**filter** — Factor investing is `filter` applied with multiple criteria: it takes the asset universe and returns assets that score highly on desired factor dimensions. Like a multi-predicate `filter` that returns elements satisfying several conditions simultaneously, multi-factor investing selects assets that are cheap AND profitable AND rising — the intersection of multiple characteristic screens.
