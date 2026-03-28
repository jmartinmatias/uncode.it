---
reviewed: 2026-03-28
level: L7
type: microstructure
uncode_analog: variance
---

# Bid-Ask-Dynamics — L7 Trading Primitive

## Primitive
The continuous widening and narrowing of the bid-ask spread in response to volatility, volume, information asymmetry, and inventory risk; the market's real-time pricing of execution cost.

## Role
Bid-ask dynamics reveal the market maker's current assessment of risk. Wide spreads mean: "I don't know where this asset is going; transacting with me is expensive." Narrow spreads mean: "I have high confidence in the fair value; I'll accept a small margin to provide liquidity." Understanding bid-ask dynamics tells traders when execution costs are high and when they can be minimized. It also reveals when informed trading is occurring: spreads that widen suddenly signal that market makers have detected informative order flow.

## Properties
- **Volatility expansion** — spreads widen linearly with volatility; higher uncertainty increases market maker compensation requirements
- **Volume contraction** — spreads narrow in high-volume periods as competition among market makers increases
- **Information asymmetry response** — spreads widen when market makers detect they may be trading with informed participants; adverse selection cost is priced into the spread
- **Time of day variation** — spreads are widest at open (accumulated uncertainty) and close (end-of-day inventory management); narrowest mid-day in most markets
- **Resilience** — after a large trade, spreads temporarily widen and then narrow back as liquidity replenishes; resilience measures recovery speed

## Behavior
```
Given: a market with competing market makers and continuous order flow
Apply: market makers continuously update bid/ask prices based on:
       - current inventory (position risk)
       - recent order flow toxicity (informed flow detection)
       - current volatility (uncertainty about fair value)
       - competition from other market makers
Yield: a bid-ask spread that reflects the current cost of providing immediate liquidity
       — wider in stress; narrower in calm; responsive to information arrival
```

## Interactions
- **spread** — bid-ask dynamics describes how and why the spread changes over time; spread is the static measurement, dynamics is the process
- **volatility** — volatility is the primary driver of spread width; vol spikes cause spread spikes
- **market-making** — market makers are the agents who produce bid-ask dynamics through their quoting behavior
- **information-asymmetry** — information asymmetry in the order flow widens spreads as market makers price in adverse selection risk
- **order-flow** — order flow that arrives in one direction repeatedly causes spreads to widen as market makers accumulate inventory

## Failure Modes
- **Spread model stagnation** — assuming spreads are constant; they are not; time-of-day and volatility patterns must be modeled
- **Spread spike blindness** — not recognizing that sudden spread widening signals informed trading activity; executing at wide spreads unnecessarily
- **Passive execution in fast markets** — using limit orders when market makers are pulling quotes rapidly; orders rest unfilled during directional moves
- **Spread estimation in thin markets** — estimating spreads from recent history in low-volume periods that does not represent spread at execution

## Composes Into
- **market-making** — market makers produce bid-ask dynamics; understanding the dynamics enables better quoting
- **execution-system** — the execution system must adapt to current bid-ask dynamics; execute aggressively when spreads are narrow
- **order-flow** — bid-ask dynamics are the market maker's response to order flow

## uncode.it Analog
**variance** — Bid-ask dynamics describes the variance of the execution cost over time: the spread is not a constant but a process that varies with market conditions. Just as variance measures how a distribution's spread changes with underlying conditions, bid-ask dynamics measures how the cost of execution changes with volatility, information, and order flow. Modeling the variance of execution cost is as important as modeling its expected value.
