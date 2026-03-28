---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: select
---

# Route — L1 Trading Primitive

## Primitive
Direct an order to a specific venue, market maker, or execution pathway; choose among available channels to optimize fill quality and minimize market impact.

## Role
Routing is where execution strategy meets market microstructure. The same order sent to different venues will receive different fills: different prices, different speeds, different information leakage. In equities, orders can be routed to NYSE, NASDAQ, BATS, dark pools, internalizers, or market makers — each with different characteristics. Smart order routing (SOR) algorithms automatically decompose orders and route fragments across venues to minimize cost. Poor routing is a systematic performance drag that most traders underestimate.

## Properties
- **Venue-specific characteristics** — each venue has different liquidity depth, speed, spread behavior, and information leakage
- **Information sensitivity** — routing to lit venues reveals the order to other participants who may front-run it; dark pools provide anonymity at the cost of fill certainty
- **Latency** — different venues have different round-trip latency; in fast-moving markets, slower venues produce worse fills
- **Fragmentation** — modern markets are fragmented across many venues; large orders typically route to multiple venues simultaneously
- **Rebate structures** — some venues pay makers and charge takers (maker-taker); others do the reverse; routing affects net transaction cost

## Behavior
```
Given: an order (direction, quantity, price conditions) and a set of available venues
Apply: evaluate each venue's current liquidity, spread, and execution characteristics
       route order (or fragments) to venues that minimize expected execution cost
Yield: order(s) submitted to optimal venue(s); fill quality improvement over naive routing
```

## Interactions
- **execute** — routing determines where execute is applied; execution quality is a function of routing quality
- **liquidity** — routing must target venues with sufficient liquidity for the order size
- **spread** — different venues have different effective spreads; routing to tighter-spread venues reduces cost
- **market-impact** — routing across multiple venues in sequence minimizes the price impact of large orders
- **dark-pool** — routing to dark pools hides order information while sacrificing fill certainty

## Failure Modes
- **Naive routing** — always routing to the primary exchange without considering alternatives; leaving better fills on the table
- **Dark pool over-reliance** — routing all flow to dark pools at the cost of low fill rates; strategy misses opportunities
- **Latency neglect** — routing to distant venues in fast-moving markets; fill by the time order arrives is materially worse than at routing time
- **Rebate chasing** — optimizing for rebate income at the cost of execution quality; saves pennies, loses dollars

## Composes Into
- **execute** — routing is the pre-step to execution; where the order goes before execute happens
- **execution-system** — smart order routing is a core component of the execution system
- **market-impact** — routing quality is a primary determinant of market impact for large orders

## uncode.it Analog
**select** — Route is the select primitive: it evaluates multiple available channels and chooses the optimal one for the current operation. Just as select evaluates multiple ready channels and processes the most appropriate, routing evaluates multiple available venues and directs the order to the venue(s) best suited to minimize execution cost given current market conditions.
