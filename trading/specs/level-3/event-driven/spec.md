---
reviewed: 2026-03-28
level: L3
type: technique
uncode_analog: on
---

# Event-Driven — L3 Trading Primitive

## Primitive
Trade around predictable events where the market has mispriced the likely outcome or the magnitude of price impact; profit from superior event analysis.

## Role
Event-driven trading exploits the fact that markets do not always correctly price the probability or magnitude of known future events. Earnings announcements, M&A announcements, FDA decisions, macro data releases, index rebalancings — all are events with known timing and uncertain outcomes. Event-driven traders develop superior analysis of the likely outcome, enter before the event (or in specific cases, after it), and capture the price move as the market reprices to reflect the actual outcome. The edge is in the analysis, not in speed.

## Properties
- **Event identification** — the event must be identified as mispriced before it occurs; post-event analysis has no edge value
- **Timing precision** — the trader must know when the event occurs and position before the information is released
- **Outcome analysis** — the edge comes from better probabilistic analysis of the event's outcome than the consensus; not just knowing the event exists
- **Binary risk** — event-driven trades often have binary outcomes; the position either profits from a correct analysis or suffers a full stop
- **Catalyst dependence** — the trade requires the catalyst (event) to occur on schedule; postponed events leave the position exposed to time decay and other risks

## Behavior
```
Given: an identified upcoming event at time T with uncertain outcome O and current market pricing P
Apply: analyze the probability distribution of outcomes; compare to market-implied probability
       if market_probability significantly differs from analyst_probability: position accordingly before T
       exit after event resolution; the thesis is resolved at T
Yield: profit when analysis of event outcome is superior to market consensus; loss when analysis is wrong
```

## Interactions
- **signal** — the event timing and analyst edge combine to create the signal
- **thesis** — the event-driven thesis is specific: "The market is pricing a 40% chance of FDA approval; our analysis suggests 70%; we go long"
- **time** — events have known timing; the trade has a built-in time horizon
- **volatility** — options often provide better risk-reward for event trades; buying options caps the loss while retaining upside

## Failure Modes
- **Event timing error** — event postponed or cancelled; position carries risk longer than intended
- **Consensus convergence** — the edge disappears as more analysts reach the same conclusion and the market prices moves
- **Binary loss** — FDA rejection, earnings miss, deal break; binary events produce maximum loss when the analysis is wrong
- **Information advantage illegality** — in equities, trading on material non-public information is illegal; the line between research edge and insider information requires careful management

## Composes Into
- **macro** — macro strategy often uses event-driven catalysts (central bank meetings, economic data) as entry triggers
- **volatility-trading** — options provide natural event-driven vehicle given their binary payoff structure
- **research-pipeline** — systematic event identification and analysis is a research pipeline function

## uncode.it Analog
**on** — Event-driven is the on primitive: register a handler for a specific event (earnings, FDA, macro release) and execute the trade when the event fires. Just as event listeners wait for a specific event and execute their handler when it occurs, event-driven trading prepares a position for a specific future event and executes the trade around that event's occurrence. The rest of the time, no action is needed.
