---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: optimizer
---

# Modern Portfolio Theory — L7 Investing Primitive

## Primitive
Markowitz's mathematical framework for constructing portfolios that maximize expected return for a given level of risk through diversification across assets with defined expected returns, variances, and covariances.

## Role
MPT is the mathematical foundation of portfolio construction. Its central insight: the risk of a portfolio is not the weighted average of its components' risks — it is lower, by the degree of non-correlation between components. This insight is why diversification works. MPT formalizes the efficient frontier: the set of portfolios that maximize expected return for each level of risk. Every active portfolio construction decision is implicitly an argument about where on the efficient frontier to position the portfolio.

## Properties
- **Efficient frontier** — the set of portfolios that maximize expected return for any given level of portfolio risk; no portfolio outside the frontier is rational
- **Covariance centrality** — portfolio risk depends on the covariance (correlation × individual risks) between all pairs of assets, not just individual asset risks
- **Mean-variance optimization** — the mathematical procedure that finds the efficient frontier given expected returns, variances, and covariances as inputs
- **Input sensitivity** — MPT is highly sensitive to input assumptions; small changes in expected returns produce large changes in optimal portfolio weights
- **Estimation error** — the inputs (expected returns especially) cannot be estimated with precision; optimized portfolios often look good on paper and poorly in practice
- **Extension basis** — MPT has been extended by CAPM, factor models, and Black-Litterman; it is the foundation, not the ceiling

## Behavior
```
Given: a set of assets with estimated expected returns, variances, and covariance matrix
Apply: solve the optimization problem to find the portfolio weights that maximize expected return for each risk level
Yield: the efficient frontier — a set of optimal portfolios with defined expected return and risk tradeoffs
```

## Interactions
- **diversification** — MPT is the mathematical proof that diversification reduces portfolio risk
- **correlation** — the key input that determines diversification benefit in MPT
- **capital-asset-pricing-model** — CAPM extends MPT to derive equilibrium expected returns
- **portfolio-construction** — MPT provides the theoretical framework for construction
- **asset-class** — MPT operates across asset classes; cross-class diversification is its primary application

## Failure Modes
- **Input garbage** — optimized portfolios built on poorly estimated inputs produce unreliable and often extreme weights
- **Normal distribution assumption** — MPT assumes returns are normally distributed; actual return distributions have fat tails
- **Static correlations** — correlations change over time, especially in crises; MPT based on historical correlations may not hold in stress
- **Ignoring estimation error** — MPT optimization amplifies estimation errors; small input errors produce large portfolio weight changes

## Composes Into
- **portfolio-construction** — MPT is the theoretical foundation
- **capital-asset-pricing-model** — CAPM extends MPT to equilibrium pricing
- **factor-models** — factor models extend MPT to explain cross-sectional returns

## uncode.it Analog
**optimizer** — MPT is an `optimizer`: given a set of assets with defined properties (expected return, variance, covariance), it finds the optimal combination (portfolio weights) that maximizes the objective (expected return) subject to constraints (risk level). Like a mathematical optimizer that finds the minimum or maximum of a function subject to constraints, MPT finds the efficient frontier — the set of constrained optimal solutions.
