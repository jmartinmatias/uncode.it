---
reviewed: 2026-03-28
level: L1
type: operation
uncode_analog: try-catch
---

# Hedge — L1 Trading Primitive

## Primitive
Take an offsetting position that reduces a specific risk exposure; pay a premium to limit the downside of an existing position.

## Role
Hedging converts a naked risk into a bounded risk. A long equity position exposed to market decline can be hedged by buying put options or shorting index futures — if the primary position loses, the hedge gains. Hedges are not free: they cost either a premium (options) or opportunity cost (short position that misses a rise). The decision to hedge is a decision to pay certain cost to reduce uncertain loss. Good hedges target specific risks (market beta, currency exposure, interest rate risk) rather than hedging everything into zero return.

## Properties
- **Specificity** — effective hedges target specific, identified risk factors; generic hedges are expensive and imprecise
- **Cost** — all hedges have a cost: options premium, borrow cost for short hedges, or opportunity cost of foregone gains
- **Partial hedging** — most hedges are partial; reducing 50% of a risk is valuable even if 100% is impractical
- **Dynamic adjustment** — optimal hedge ratio changes as the primary position changes; static hedges become misaligned
- **Correlation dependence** — hedge effectiveness depends on the correlation between the hedge instrument and the exposure; correlations change in crises

## Behavior
```
Given: an existing position with defined risk exposure to factor F
Apply: establish an offsetting position in an instrument that gains when F moves adversely
Yield: net exposure to F reduced by hedge ratio; portfolio P&L now less sensitive to F
       — primary position upside partially retained; downside partially protected
```

## Interactions
- **risk** — hedging reduces risk; the hedge ratio determines how much
- **cost** — hedging is not free; the expected cost of the hedge must be weighed against the expected benefit
- **position** — the hedge creates a new position that must be tracked separately
- **correlation** — the effectiveness of a hedge depends on correlation between hedge and primary; correlations change
- **exposure** — hedging reduces specific exposure without eliminating the primary position

## Failure Modes
- **Hedge-and-forget** — establishing a hedge and not adjusting as positions change; hedge becomes sized incorrectly over time
- **Correlation breakdown** — relying on a hedge instrument that becomes uncorrelated in exactly the stress scenario it is intended to protect against
- **Over-hedging** — hedging so aggressively that expected return approaches zero; the strategy no longer makes sense to run
- **Basis risk** — hedging with an instrument that is similar but not identical to the exposure; the hedge may diverge from the primary at the worst time

## Composes Into
- **risk-management** — hedging is a tool within the risk management pattern
- **market-neutral** — a strategy type that uses hedging to eliminate market exposure entirely
- **long-short** — hedging market beta while retaining asset-specific exposure

## uncode.it Analog
**try-catch** — Hedge is the try-catch primitive: it defines a recovery path that activates when the primary operation (the main position) fails. Just as try-catch runs the main computation and catches specific error types with specific handlers, a hedge runs in parallel with the primary position and activates (produces gains) when the primary encounters a specific adverse outcome. The hedge does not prevent the primary from failing — it limits the consequences.
