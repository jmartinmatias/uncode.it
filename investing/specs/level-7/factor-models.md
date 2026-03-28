---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: multi-regression
---

# Factor Models — L7 Investing Primitive

## Primitive
Frameworks explaining cross-sectional return variation through exposure to systematic risk factors; Fama-French three-factor model and extensions show that value, size, momentum, profitability, and investment predict returns beyond market beta.

## Role
Factor models extend CAPM by demonstrating that multiple systematic risk factors — not just market beta — explain cross-sectional return variation. The Fama-French three-factor model added value (HML: high book-to-market minus low) and size (SMB: small minus big) to market beta and explained most of the variation that CAPM left as alpha. Subsequent work added momentum (WML), profitability (RMW), and investment (CMA). Factor models provide the language for decomposing returns into explained (factor exposure) and unexplained (true alpha) components — essential for honest performance evaluation.

## Properties
- **Multi-factor structure** — return = risk-free + β_market × MRP + β_value × HML + β_size × SMB + β_momentum × WML + ... + alpha
- **Economic intuition requirement** — factors must have an economic rationale (risk-based: small companies are riskier; or behavioral: value stocks are neglected) to be credible rather than data-mined
- **Persistence across markets** — robust factors persist across geographies, time periods, and asset classes; factors that only appear in one sample are suspect
- **Factor construction details** — factor returns depend on implementation: how variables are measured, how portfolios are formed, how frequently they are rebalanced
- **Alpha reduction** — as factor models become more complete, the alpha left unexplained becomes smaller; much "alpha" is really factor exposure to known premia
- **Crowding risk** — as more investors target factor premia explicitly, premiums may compress or timing of factor returns may change

## Behavior
```
Given: a portfolio's return history and factor return series
Apply: regress portfolio returns on factor returns to decompose return into factor exposures and true alpha
Yield: estimated factor loadings showing how much of return came from systematic factor exposure vs. genuine security selection skill
```

## Interactions
- **capital-asset-pricing-model** — factor models extend CAPM from one to multiple systematic factors
- **factor-investing** — factor investing implements the factor model framework in portfolio construction
- **performance-attribution** — factor models are the primary tool for attributing portfolio returns
- **modern-portfolio-theory** — factor models extend MPT's framework for understanding portfolio risk

## Failure Modes
- **Factor zoo** — hundreds of proposed factors in academic literature; most are data-mined and do not represent genuine risk premia
- **Factor timing** — switching between factors based on recent performance; the factors with worst recent returns often have best expected forward returns
- **Gross factor fetishism** — evaluating factor investing by gross factor returns without considering implementation costs
- **Single-factor reliance** — relying on one factor (e.g., only value) without considering multi-factor portfolios with better risk-adjusted returns

## Composes Into
- **factor-investing** — the strategy that implements factor model insights
- **performance-attribution** — factor models are the attribution framework
- **behavioral-finance** — behavioral finance explains the behavioral origin of some factor premia

## uncode.it Analog
**multi-regression** — Factor models are `multi-regression`: they explain investment returns as a linear combination of multiple predictor variables (factors), each with an estimated coefficient (factor loading). Like a multiple regression `y = β₀ + β₁x₁ + β₂x₂ + ... + ε`, a factor model says `return = rf + β_mkt×MRP + β_val×HML + β_mom×WML + ... + alpha`. The residual `ε` (alpha) is what cannot be explained by the factors — genuine skill or unexplained luck.
