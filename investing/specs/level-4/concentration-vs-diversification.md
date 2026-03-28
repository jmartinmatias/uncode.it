---
reviewed: 2026-03-28
level: L4
type: pattern
uncode_analog: tradeoff
---

# Concentration vs. Diversification — L4 Investing Primitive

## Primitive
The fundamental tension between holding few positions with high potential return (concentration) and holding many positions with lower variance (diversification); every portfolio design resolves this tension explicitly or by default.

## Role
Concentration and diversification are not opposing strategies — they are the two poles of a single dimension that every investor must consciously position along. Buffett's concentrated Berkshire portfolio and a low-cost total market index fund are both valid resolutions of this tension for different investors with different skills. The key insight: diversification is the appropriate strategy when you don't have demonstrably superior information about individual investments; concentration is appropriate only when you do. Most investors who concentrate are neither informed enough to justify it nor disciplined enough to maintain it through the inevitable drawdowns.

## Properties
- **Information edge dependency** — concentration is justified only when the investor genuinely has better information or analysis than the market on specific investments
- **Diversification as default** — for most investors, diversification is the correct default; the burden of proof is on concentration
- **Volatility/return tradeoff** — concentration increases both upside and downside; diversification reduces both
- **Maximum position limits** — even concentrated investors set position limits (10-20% maximum); unlimited concentration is speculation, not investing
- **Track record requirement** — an investor should not concentrate until they have a multi-year track record demonstrating that their individual security selection adds value
- **Psychological sustainability** — concentrated portfolios experience more severe drawdowns; if the investor cannot emotionally sustain the drawdown, the strategy will fail regardless of analytical quality

## Behavior
```
Given: a set of investment candidates with varying conviction levels and a defined analytical capability
Apply: concentrate capital in high-conviction ideas if analytical edge is demonstrable; diversify broadly if analytical edge is not demonstrated
Yield: a portfolio that appropriately matches the investor's actual edge: concentrated for genuine analysts, diversified for everyone else
```

## Interactions
- **diversification** — the pole toward which broad portfolios move
- **conviction-sizing** — the mechanism that implements the concentration/diversification balance
- **risk** — concentration amplifies risk; the appropriate risk tolerance determines the appropriate concentration level
- **portfolio-construction** — concentration vs. diversification is the first-order portfolio design decision
- **permanent-capital-loss-avoidance** — concentration is the primary risk to permanent capital loss; diversification is the primary protection

## Failure Modes
- **False concentration** — holding 15 highly correlated positions and calling it a concentrated portfolio; the effective number of independent bets is much lower than the number of positions
- **Forced concentration** — being too concentrated because position sizes were not managed as winners grew
- **Diversification theater** — holding 50 positions with 2% each, achieving index-like returns while paying active management attention and cost
- **Conviction overestimation** — concentrating based on felt conviction rather than analyzed conviction; the confident investor who is wrong suffers permanent capital loss

## Composes Into
- **portfolio-construction** — concentration/diversification is the defining dimension of portfolio design
- **conviction-sizing** — the operational implementation of this tension
- **portfolio-management** — managing concentration over time as positions grow and shrink

## uncode.it Analog
**tradeoff** — Concentration vs. diversification is the investing `tradeoff`: a two-sided tension where improving one side requires sacrificing the other. Like a computational tradeoff (space vs. time, consistency vs. availability), the investing tradeoff offers no dominated choice — the optimal resolution depends on the investor's analytical edge, risk tolerance, and behavioral discipline. Ignoring the tradeoff and defaulting to one extreme (pure index or extreme concentration) is not resolving it; it is accepting the costs of not deciding.
