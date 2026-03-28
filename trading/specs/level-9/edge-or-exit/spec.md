---
reviewed: 2026-03-28
level: L9
type: philosophy
uncode_analog: assert
---

# Edge-or-Exit — L9 Trading Primitive

## Primitive
The fundamental requirement that every trade must have a positive-expectancy reason to exist; trading without demonstrable edge is donation to better-prepared participants.

## Role
Edge-or-exit is the philosophical bedrock of disciplined trading. It holds that the only rational reason to take risk in markets is a demonstrated, positive-expectancy advantage. Without edge, the negative-expectancy of transaction costs makes all trading a guaranteed long-run loss. The philosophy requires intellectual honesty: if you cannot articulate precisely what advantage you have in a specific trade, you should not be in it. It is the antidote to the most common trading failure mode — trading for entertainment, action, or the hope that something will work out.

## Properties
- **Falsifiability requirement** — the stated edge must be falsifiable; if no outcome would convince the trader that edge is absent, the claim of edge is not honest
- **Specificity requirement** — "I'm a good trader" is not edge; "this strategy has produced +0.8% expectancy per trade over 500 live trades in this market regime" is edge
- **Continuous monitoring** — edge must be re-validated continuously; an edge that decays must be recognized and the strategy either improved or exited
- **Cost inclusion** — edge must be positive after all costs: spread, commissions, slippage, market impact, financing; gross edge is not tradeable edge
- **No-edge consequence** — the logically consistent response to no-edge detection is exit from the strategy; continuing to trade without edge is irrational

## Behavior
```
Given: a trading strategy with a trade history or a proposed new trade
Apply: compute or estimate expectancy net of all costs
       if expectancy > 0 with statistical confidence: trade is justified
       if expectancy ≤ 0 or undemonstrated: exit or don't enter
       continuously re-test as market conditions change
Yield: a portfolio of only positive-expectancy strategies; elimination of speculative trading without demonstrated edge
```

## Interactions
- **expectancy** — the quantitative tool for demonstrating edge; expectancy > 0 is the test
- **edge** — edge-or-exit is the philosophy that makes edge the mandatory prerequisite for any trading activity
- **market-efficiency** — market efficiency sets the context for where edge is possible
- **process-over-outcome** — edge-or-exit focuses on whether the process has positive expectancy, not whether any individual trade won

## Failure Modes
- **Edge rationalization** — inventing post-hoc explanations for why a trade has edge when the honest answer is hope
- **Selective edge claims** — pointing to winning trades as evidence of edge without accounting for losing trades; confirmation bias in edge evaluation
- **Edge dogmatism** — refusing to abandon a strategy after it has clearly lost edge because of attachment to the original thesis
- **Action compulsion** — trading because not trading feels like missing out; the compulsion to act overrides the requirement for edge

## Composes Into
- **research-pipeline** — edge-or-exit is the philosophical foundation for systematic research; every stage asks "does this have edge?"
- **trade-review** — edge evaluation is a central component of trade review
- **market-as-teacher** — the market's P&L verdict is the final arbiter of whether edge exists

## uncode.it Analog
**assert** — Edge-or-exit is the assert primitive: it establishes a precondition (edge exists and is demonstrated) that must be true before the program (trading) is allowed to proceed. Just as assert terminates a program if a specified condition is false, edge-or-exit requires stopping trading if the condition (demonstrated positive expectancy) is false. There is no graceful failure mode; the assert either passes (edge exists; trade) or fails (no edge; don't trade).
