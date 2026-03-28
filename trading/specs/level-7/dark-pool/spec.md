---
reviewed: 2026-03-28
level: L7
type: microstructure
uncode_analog: buffer
---

# Dark-Pool — L7 Trading Primitive

## Primitive
An off-exchange trading venue where orders are hidden from the public market; reduces market impact for large trades by preventing information leakage to other participants.

## Role
Dark pools solve the large-order problem. When an institutional investor needs to buy or sell 500,000 shares, submitting that order to a lit exchange immediately reveals the intention to all other participants, who will front-run the order, driving price adversely. Dark pools allow buyers and sellers to transact anonymously, matching orders internally without revealing them to the market. The trade-off: better execution for large orders (less market impact) at the cost of fill certainty (no guarantee the order will find a match) and potential adverse selection against more sophisticated dark pool participants.

## Properties
- **Order anonymity** — orders are not visible to the market until a match is found and trade is reported
- **No displayed liquidity** — unlike lit exchanges, there is no visible order book; participants cannot see resting interest
- **Midpoint matching** — most dark pools match orders at the midpoint of the current bid-ask spread, providing price improvement over lit execution
- **Fill uncertainty** — there is no guarantee of fill; if no matching order arrives, the order sits unfilled until it is cancelled
- **Adverse selection risk** — sophisticated participants (HFT) may infer information from dark pool order flow; the intended anonymity is imperfect

## Behavior
```
Given: a large order that would cause significant market impact if submitted to a lit exchange
Apply: route to dark pool; order rests anonymously without being displayed
       if a matching contra-side order arrives: trade at midpoint; both orders filled with no market impact
       if no contra-side: order remains unfilled; routing algorithm may eventually route to lit exchange
Yield: filled orders at midpoint price (better than lit spread) with no visible market impact
       unfilled orders redirected to alternative venues after waiting period
```

## Interactions
- **market-impact** — dark pools minimize market impact for large orders; their primary purpose
- **liquidity** — dark pools provide liquidity for large trades that lit markets cannot absorb without significant impact
- **information-asymmetry** — dark pools reduce information leakage; but sophisticated participants can still infer flow from execution patterns
- **route** — routing decisions determine how much flow goes to dark pools vs. lit venues

## Failure Modes
- **HFT toxicity in dark pools** — HFT firms participate in dark pools and may trade against institutional order flow; adverse selection may be as bad as lit markets
- **Fill rate collapse** — over-routing to dark pools; low fill rates mean the strategy cannot trade at intended pace
- **Information leakage through dark pool brokers** — some brokers share dark pool order information with proprietary trading desks; the anonymity is violated
- **Regulatory scrutiny** — dark pool practices are heavily scrutinized; regulatory changes can alter dark pool economics rapidly

## Composes Into
- **execution-system** — smart order routing decides when to route to dark pools vs. lit venues
- **market-impact** — dark pools are the primary tool for minimizing market impact of large orders
- **order-flow** — dark pools internalize a significant fraction of total order flow, affecting price discovery on lit exchanges

## uncode.it Analog
**buffer** — A dark pool is the buffer primitive: it collects orders and batches them for matching without exposing them to the external system (the lit market) until a match is found. Just as a buffer holds data internally until it can be efficiently processed in a batch, a dark pool holds orders internally until a matching contra-side order arrives, processing the trade without the latency and information leakage of real-time public order submission.
