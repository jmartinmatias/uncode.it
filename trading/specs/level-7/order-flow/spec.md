---
reviewed: 2026-03-28
level: L7
type: microstructure
uncode_analog: stream
---

# Order-Flow — L7 Trading Primitive

## Primitive
The stream of buy and sell orders arriving at a venue over time; the distinction between informed (alpha-motivated) and uninformed (liquidity-motivated) order flow is the central question of market microstructure.

## Role
Order flow is the heartbeat of a market. Every price move is caused by order flow: more buy orders than sell orders push prices up; more sell orders push them down. The critical microstructure insight is that not all order flow is equal. Informed flow comes from participants who know something about future price direction — they trade to profit from their information. Uninformed flow comes from participants who must trade for liquidity or risk management reasons — they do not have directional information. Market makers profit from uninformed flow and lose to informed flow.

## Properties
- **Flow composition** — the ratio of informed to uninformed flow determines how much price discovery occurs and how adversely market makers are selected against
- **Directionality** — order flow has a direction at each moment; order flow imbalance (more buys than sells or vice versa) predicts short-term price movement
- **Toxicity** — toxic flow is informed flow; non-toxic flow is uninformed; market makers charge higher spreads for more toxic flow
- **Fragmentation** — in modern markets, order flow is spread across many venues; each venue sees a fraction of total flow; the consolidated tape provides the complete picture
- **Internalization** — broker-dealers internalize retail order flow, matching it against proprietary inventory before routing to exchanges; this flow never reaches the public market

## Behavior
```
Given: a real-time stream of orders arriving at a venue
Apply: classify each order as likely informed or uninformed based on size, timing, and venue
       measure order flow imbalance: (buy volume - sell volume) / total volume
Yield: real-time order flow signal; informed flow imbalance predicts short-term price moves
       — market makers use flow classification to adjust spreads and quotes
```

## Interactions
- **price-discovery** — order flow is the mechanism of price discovery; information is incorporated into prices through order flow
- **market-impact** — large informed order flow moves prices more than uninformed flow of the same size
- **bid-ask-dynamics** — market makers widen spreads when they detect toxic (informed) order flow
- **dark-pool** — dark pools are designed to attract uninformed order flow by providing anonymity

## Failure Modes
- **Flow misclassification** — treating informed flow as uninformed; market makers trade against information and lose systematically
- **Fragmented flow picture** — analyzing a single venue's order flow without the consolidated view; missing the full picture
- **Latency in flow signal** — by the time order flow imbalance is computed and acted upon, the price has already moved
- **Adverse selection** — a market maker who consistently trades with informed participants without recognizing it will slowly lose money on every trade

## Composes Into
- **price-discovery** — order flow is the mechanism through which price discovery occurs
- **market-making** — market-making is the strategy of providing liquidity to the order flow stream
- **information-asymmetry** — order flow is where information asymmetry is expressed as market action

## uncode.it Analog
**stream** — Order flow is the stream primitive: a continuous, time-ordered sequence of buy and sell events flowing through the market. Just as a data stream must be processed in real time and loses information value as it ages, order flow must be processed immediately — a 100-millisecond-old flow imbalance signal has already been traded on by faster participants. The order flow stream is the primary data structure of market microstructure.
