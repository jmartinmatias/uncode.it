---
reviewed: 2026-03-28
level: L2
type: structure
uncode_analog: constant
---

# Thesis — L2 Trading Primitive

## Primitive
The specific, falsifiable reason a trade is expected to be profitable; the invariant belief that drives all decisions from entry through exit.

## Role
The thesis is the why. Without a thesis, a trade is speculation — a bet without reasoning. The thesis must be specific enough to be falsifiable: not "I think this stock will go up" but "The market has mispriced this company's earnings power relative to its peers; when Q3 earnings report in 4 weeks confirms the discrepancy, price should re-rate." A proper thesis specifies not just the direction but the mechanism, the evidence that would confirm it, and — critically — the evidence that would invalidate it. Exit from a thesis-break is more important than the original entry.

## Properties
- **Specificity** — must specify the mechanism, not just the direction; "I think it goes up" is not a thesis
- **Falsifiability** — must specify what evidence would invalidate the thesis; unfalsifiable theses cannot guide exit decisions
- **Time-horizon** — must specify when the thesis expects to be confirmed or falsified; "eventually" is not a time horizon
- **Exit-driving** — the thesis determines exit: exit when confirmed (target), exit when invalidated (thesis-break), or exit when time horizon expires (time stop)
- **Independence from P&L** — the thesis is about market conditions, not about current P&L; exiting because you are down is not thesis-based

## Behavior
```
Given: market observation, signal, and structural analysis
Apply: formulate: mechanism (why price should move) + catalyst (what will cause it) + falsifier (what would prove it wrong) + time horizon
Yield: written thesis statement that drives entry, management, and exit decisions for the trade
       — the thesis is held constant as market prices fluctuate; only market evidence changes it, not price alone
```

## Interactions
- **signal** — the signal is the raw observation; the thesis is the signal elevated to a specific causal belief
- **setup** — the setup is the market configuration that confirms the thesis conditions are present
- **thesis-break** — the event that invalidates the thesis; triggers exit regardless of current P&L
- **exit** — exit is triggered by thesis conditions, not by price level alone
- **edge** — the thesis is the statement of why this specific trade has edge

## Failure Modes
- **Price-dependent thesis** — thesis that changes based on whether the position is profitable; rationalization disguised as analysis
- **Unfalsifiable thesis** — "the company is undervalued"; no evidence specified that would prove it wrong; cannot drive exit
- **Thesis abandonment under pressure** — changing the thesis under pressure to avoid exiting a losing trade; the thesis becomes whatever justifies the current position
- **Missing time horizon** — thesis without expiration; trades become indefinite holdings when time horizon is absent

## Composes Into
- **trade** — every trade is built on a thesis; the thesis determines the trade lifecycle
- **thesis-break** — the pattern that monitors for thesis invalidation
- **edge** — the thesis is the articulation of edge in a specific opportunity

## uncode.it Analog
**constant** — Thesis is the constant primitive of a trade: it is defined once at entry and held invariant throughout the trade lifecycle, driving all subsequent decisions. Just as a constant does not change based on the state of other computations, the thesis does not change based on current P&L or price movement — only on evidence that the underlying market mechanism has changed. When the constant changes (thesis breaks), the entire computation (trade) must be terminated and rebuilt.
