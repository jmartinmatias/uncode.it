---
reviewed: 2026-03-28
level: L7
type: framework
uncode_analog: state-machine
---

# Market Cycle Theory — L7 Investing Primitive

## Primitive
Howard Marks's framework: markets move in predictable cycles of expanding and contracting risk appetite, fear, and greed; understanding where in the cycle you are is valuable even if predicting exact turning points is not possible.

## Role
Market cycle theory acknowledges what EMH underemphasizes: markets are not static; they oscillate between periods of excessive optimism (expensive assets, too much risk-taking, low expected returns) and excessive pessimism (cheap assets, excessive risk aversion, high expected returns). The cycle-aware investor uses current market sentiment, valuation levels, credit availability, and investor behavior to gauge cycle position — not to time exact tops and bottoms, but to calibrate how aggressive or defensive the portfolio should be. Buying when others are fearful and selling when others are greedy is the cycle theory's practical implication.

## Properties
- **Cycle structure** — each major cycle has an upswing (expanding credit, rising confidence, increasing risk-taking) and a downswing (contracting credit, rising fear, deleveraging)
- **Unknowable timing** — where in the cycle we are can be estimated; when the cycle will turn cannot be reliably predicted
- **Sentiment as contrarian signal** — extreme optimism signals late-cycle (reduce risk); extreme pessimism signals early-cycle (add risk)
- **Valuation cycle** — cycle position and valuation levels are related: late cycles have expensive assets (low forward returns); early cycles have cheap assets (high forward returns)
- **Credit cycle** — the credit cycle (availability and terms of borrowing) often leads the asset cycle; tightening credit is an early warning of cycle turn
- **Self-reinforcing dynamics** — cycles are self-reinforcing in both directions: rising prices attract buyers who push prices higher; falling prices trigger selling that pushes prices lower

## Behavior
```
Given: current market valuation levels, credit conditions, investor sentiment, and behavioral indicators
Apply: estimate cycle position using multiple indicators; calibrate portfolio risk posture accordingly
Yield: a portfolio that is more defensively positioned in late-cycle conditions and more aggressively positioned in early-cycle conditions
```

## Interactions
- **behavioral-finance** — cycles are partly behavioral; fear and greed drive the cycle's extremes
- **sector-rotation** — cycle position determines which sectors should be overweighted
- **permanent-capital-loss-avoidance** — cycle awareness is one tool for avoiding late-cycle permanent losses
- **market-cycle-theory** — the framework itself

## Failure Modes
- **Cycle timing precision** — believing you can call the exact top or bottom; markets can remain irrational longer than any investor can remain solvent
- **Cycle as excuse** — using "late cycle" reasoning to avoid owning good businesses at reasonable prices for years
- **Single-cycle focus** — focusing on the market cycle while ignoring the business cycle, credit cycle, and individual company cycles
- **Cycle consensus** — when the "late cycle" thesis is consensus, it is already priced in; cycle awareness generates alpha only when it differs from the market's view

## Composes Into
- **sector-rotation** — cycle theory drives sector rotation implementation
- **behavioral-finance** — provides the behavioral substrate that creates cycles
- **long-term-thinking** — the patient investor survives through multiple cycles by not over-reacting to any single one

## uncode.it Analog
**state-machine** — Market cycle theory is a `state-machine`: the market transitions between a finite set of states (early cycle, mid cycle, late cycle, recession) with transition probabilities that depend on current conditions (valuations, credit, sentiment). Like a state machine where current state determines behavior and transition conditions, the market's current cycle state determines expected returns and appropriate portfolio posture.
