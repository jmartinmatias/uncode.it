---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: linear-model
---

# Capital Asset Pricing Model — L7 Investing Primitive

## Primitive
A model that prices systematic risk: expected return = risk-free rate + beta × equity risk premium; beta measures an asset's sensitivity to market movements; the theoretical benchmark for risk-adjusted return evaluation.

## Role
CAPM provides the simplest answer to the question: what return should I expect for taking this risk? By separating risk into systematic (cannot be diversified away) and idiosyncratic (can be diversified away), CAPM says: you should only be compensated for bearing systematic risk. The equity risk premium is the market's compensation for bearing the systematic risk of equities; beta tells you how much of that premium a specific asset should earn. CAPM's empirical record is mixed — beta alone poorly predicts cross-sectional returns — but its conceptual framework (risk-free rate + risk premium × risk quantity) is the foundation for all more sophisticated models.

## Properties
- **Two-factor structure** — expected return is decomposed into risk-free rate (reward for waiting) and risk premium × beta (reward for bearing systematic risk)
- **Beta definition** — beta = covariance(asset, market) / variance(market); measures how much the asset amplifies market movements
- **Systematic vs. idiosyncratic** — CAPM says idiosyncratic risk should not be compensated because it can be diversified away for free
- **Empirical limitations** — CAPM's prediction that only beta determines expected returns is empirically refuted; value, size, momentum, and quality all predict returns beyond beta
- **Alpha definition** — alpha in CAPM is return above what beta exposure predicts; positive alpha is evidence of genuine skill or mispricing
- **Equilibrium basis** — CAPM assumes all investors hold the market portfolio; this is an equilibrium result, not a description of any individual investor

## Behavior
```
Given: an asset's beta and the current risk-free rate and equity risk premium
Apply: Expected Return = Rf + β × (Rm - Rf) where Rf = risk-free rate, β = systematic risk, (Rm - Rf) = equity risk premium
Yield: the expected return for the level of systematic risk the asset carries; actual returns above this are alpha
```

## Interactions
- **modern-portfolio-theory** — CAPM extends MPT to equilibrium expected returns
- **factor-models** — Fama-French extends CAPM by adding size and value factors
- **benchmark** — CAPM provides the theoretical framework for risk-adjusted benchmark comparison
- **performance-attribution** — alpha is defined relative to CAPM beta exposure
- **risk** — CAPM operationalizes systematic risk through beta

## Failure Modes
- **Beta as sufficient risk measure** — using beta alone to assess risk ignores liquidity risk, leverage risk, and idiosyncratic risk
- **Linear model inappropriateness** — assuming the linear relationship between beta and return holds in all market conditions; it breaks down in crises
- **Estimation period sensitivity** — beta estimates are sensitive to the measurement period; a different period produces a different beta
- **Alpha without explanation** — claiming alpha without understanding what generates it; unexpected positive alpha is as suspicious as unexpected negative alpha

## Composes Into
- **factor-models** — Fama-French is CAPM plus additional systematic factors
- **performance-attribution** — CAPM alpha is a key attribution measure
- **modern-portfolio-theory** — CAPM is the equilibrium extension of MPT

## uncode.it Analog
**linear-model** — CAPM is a `linear-model`: E[R] = intercept + slope × predictor, where intercept = risk-free rate, slope = equity risk premium, and predictor = beta. Like a linear regression that predicts an outcome from a single explanatory variable, CAPM predicts expected return from a single risk variable (beta). Its limitations — the real world has multiple risk factors, non-linear effects, and regime changes — mirror the limitations of linear regression when applied to non-linear phenomena.
