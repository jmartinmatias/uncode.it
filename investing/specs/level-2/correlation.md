---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: pair
---

# Correlation — L2 Investing Primitive

## Primitive
The degree to which the returns of two assets move together; the structural relationship that determines how much diversification benefit combining them provides.

## Role
Correlation is the invisible architecture of the portfolio. Two assets with high correlation provide little diversification benefit when held together — they rise and fall in tandem, so the portfolio's risk is simply the average of their individual risks. Two assets with low or negative correlation provide significant diversification benefit — their errors cancel, reducing portfolio risk below the weighted average of individual risks. Understanding correlation is necessary for understanding what the portfolio actually looks like from a risk perspective, as opposed to what its individual components look like.

## Properties
- **Range** — correlation ranges from -1 (perfectly negatively correlated) to +1 (perfectly positively correlated); 0 means no linear relationship
- **Conditional instability** — correlations measured in calm markets often spike toward +1 in crises; diversification benefits can evaporate when most needed
- **Measurement period dependency** — correlations estimated from different time periods can differ substantially; historical correlation is an imperfect predictor of future correlation
- **Spurious correlation** — statistical correlation does not imply causal relationship; correlations change when conditions change
- **Factor correlation** — assets that appear uncorrelated often share factor exposures that cause correlated behavior under specific conditions
- **Asymmetric correlation** — assets may be more correlated in down markets than in up markets; the worst case is higher correlation than history suggests

## Behavior
```
Given: two assets with historical return series
Apply: calculate the covariance of returns divided by the product of their standard deviations
Yield: a correlation coefficient between -1 and +1, indicating the strength and direction of their historical return relationship
```

## Interactions
- **diversification** — correlation determines how much diversification benefit two assets provide when combined
- **portfolio-construction** — portfolio design uses correlation matrix to construct efficient portfolios
- **modern-portfolio-theory** — MPT's core insight is that portfolio risk depends on correlations, not just individual asset risks
- **asset-class** — assets within the same class tend to be more correlated than assets across classes

## Failure Modes
- **Treating historical correlation as future correlation** — correlations shift; especially dangerous to assume crisis correlations match calm-period estimates
- **Correlation vs. causation confusion** — two assets correlated historically may diverge when the common factor driving the correlation changes
- **Ignoring tail correlation** — normal-period correlations understate how correlated assets become in severe market dislocations

## Composes Into
- **modern-portfolio-theory** — correlation is the input that drives MPT's efficient frontier
- **portfolio-construction** — correlation matrix guides position combination decisions
- **diversification** — correlation determines diversification benefit
- **risk-monitoring** — monitoring correlation stability is part of portfolio risk management

## uncode.it Analog
**pair** — Correlation is the `pair` relationship between two assets: a structured tuple that describes how the two elements move together. Like `pair(a, b)` that captures the relationship between two values as a first-class entity, correlation captures the return relationship between two assets as a portfolio-level primitive. The correlation of a pair determines how the pair contributes to portfolio risk — not just the individual elements.
