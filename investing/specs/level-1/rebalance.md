---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: normalize
---

# Rebalance — L1 Investing Primitive

## Primitive
Restore a portfolio to its target weights by selling assets that have grown beyond their target allocation and buying assets that have fallen below theirs; the discipline of buying low and selling high systematically.

## Role
Rebalancing is the mechanical implementation of contrarianism: it forces the investor to sell what has appreciated and buy what has declined, maintaining target portfolio characteristics over time. Without rebalancing, a portfolio naturally concentrates into its recent winners — which may or may not be its best future performers. With rebalancing, the portfolio maintains the risk and diversification characteristics that were deliberately designed. Rebalancing also provides systematic discipline that removes emotional decision-making from routine portfolio maintenance.

## Properties
- **Disciplined contrarianism** — rebalancing sells recent winners and buys recent losers; mechanically implements buy-low, sell-high
- **Threshold vs. calendar** — rebalancing can trigger on calendar (quarterly, annually) or threshold (when allocation drifts beyond X%); threshold is generally more efficient
- **Tax friction** — rebalancing in taxable accounts triggers capital gains; must be weighed against the benefit of restored target weights
- **Transaction cost** — each rebalancing trade incurs costs; frequent rebalancing may consume more in friction than it saves in risk management
- **Volatility capture** — in volatile markets, rebalancing captures the volatility premium by systematically selling high and buying low
- **Asset class behavior** — rebalancing between negatively correlated assets (stocks and bonds) provides more benefit than rebalancing within asset classes

## Behavior
```
Given: a portfolio with current weights that have drifted from target weights due to price movements
Apply: sell assets exceeding their target weight, buy assets below their target weight
Yield: portfolio restored to target weights, with proceeds from winners funding purchases of laggards
```

## Interactions
- **allocate** — rebalance restores the allocations that allocate originally established
- **sell** — rebalance applies sell to winners; the sell must be evaluated for tax impact
- **buy** — rebalance applies buy to laggards; the buy must have a valid thesis
- **tax-efficiency** — rebalancing in taxable accounts has tax costs; use tax-advantaged accounts when possible
- **portfolio-construction** — the deliberate design that defines the target weights rebalance maintains

## Failure Modes
- **Rebalancing into declining asset classes** — mechanically buying an asset class whose fundamentals have permanently deteriorated
- **Excessive frequency** — rebalancing so often that transaction costs and taxes erode all benefit
- **Rebalancing away from great businesses** — selling a compounding business because it has grown large; conviction sizing may justify letting winners run
- **Tax blindness** — triggering large short-term capital gains through rebalancing in taxable accounts

## Composes Into
- **portfolio-management** — ongoing process of which rebalancing is a key component
- **tax-management** — rebalancing must be coordinated with tax optimization
- **portfolio-construction** — rebalancing maintains the portfolio design over time

## uncode.it Analog
**normalize** — Rebalance is `normalize` applied to portfolio weights: it takes a state that has drifted from the desired distribution and restores it to the specified target, correcting drift systematically. Like normalizing a vector to unit length or a probability distribution to sum to 1, rebalancing restores the portfolio to its intended proportions after market movements have distorted them.
