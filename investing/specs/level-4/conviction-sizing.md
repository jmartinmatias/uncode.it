---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: weight
---

# Conviction Sizing — L4 Investing Primitive

## Primitive
Allocate capital in proportion to genuine conviction level; the pattern of ensuring that the portfolio's position sizes reflect the investor's actual confidence hierarchy rather than equal-weighting or arbitrary allocation.

## Role
Conviction sizing is where analysis becomes action. The investor who has done thorough analysis, built a strong thesis, and identified a high-margin-of-safety investment must then ask: how much of the portfolio should this be? Equal-weighting everything abandons the information content of analysis; concentration-without-conviction creates risk without edge. Conviction sizing says: allocate more to higher-conviction ideas, but distinguish between felt conviction (comfortable) and actual conviction (backed by analysis and track record). Most investors systematically overestimate their conviction.

## Properties
- **Conviction hierarchy** — positions are ranked by conviction level; sizing reflects the hierarchy
- **Self-assessment honesty** — the hardest part; most investors feel high conviction about every position; track record of past conviction/outcome pairs is the only calibration tool
- **Kelly criterion reference** — the Kelly formula provides a theoretical optimal sizing; in practice, half-Kelly is more robust to estimation error in the probability and edge inputs
- **Maximum position policy** — regardless of conviction, maximum single-position size is capped (typically 10-15% for concentrated investors, 5% for diversified)
- **Portfolio concentration** — high conviction sizing naturally produces a concentrated portfolio; concentration is appropriate for high-quality, well-analyzed ideas with wide margins of safety
- **Dynamic adjustment** — as thesis evolves (strengthens or weakens), sizing should be adjusted; new information changes conviction level

## Behavior
```
Given: a set of investment theses with different conviction levels, expected returns, and margin-of-safety magnitudes
Apply: rank theses by conviction; allocate capital in proportion to conviction rank, bounded by maximum position policy
Yield: a portfolio where the largest positions are the highest-conviction ideas, with smaller positions for lower-conviction ideas
```

## Interactions
- **size** — conviction sizing implements the size operation using conviction as the primary input
- **thesis** — the thesis quality is the basis for conviction level
- **portfolio-construction** — conviction sizing is the position-sizing component of portfolio construction
- **risk** — large positions amplify both return and loss; sizing must account for downside scenario even at high conviction

## Failure Modes
- **Confidence-conviction conflation** — measuring conviction by how comfortable the idea feels rather than by the quality of the analysis supporting it
- **Equal-weighting as default** — sizing all positions at 2-3% regardless of conviction; this is not a strategy, it is analysis avoidance
- **Maximum position policy violation** — letting conviction override risk discipline; unlimited concentration is not conviction-based, it is recklessness
- **Static sizing** — not reducing a position when conviction decreases due to thesis evolution

## Composes Into
- **portfolio-construction** — conviction sizing is the position-sizing component
- **portfolio-management** — sizing is monitored and adjusted as conviction evolves
- **concentration-vs-diversification** — conviction sizing is the resolution of this tension

## uncode.it Analog
**weight** — Conviction sizing is `weight` applied to the portfolio: it takes each investment thesis and multiplies it by a weight proportional to conviction, producing weighted capital allocations. Like `weighted_average(values, weights)` that gives more influence to higher-weighted elements, conviction sizing gives more capital to higher-conviction ideas — making the portfolio's returns more sensitive to the ideas where the investor's analytical edge is greatest.
