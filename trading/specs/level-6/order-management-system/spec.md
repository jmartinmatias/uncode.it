---
reviewed: 2026-03-28
level: L6
type: system
uncode_analog: state
---

# Order-Management-System — L6 Trading Primitive

## Primitive
The system that tracks all orders across all venues throughout their complete lifecycle — from submission through partial fills, modifications, cancellations, and final completion or expiration.

## Role
The order management system (OMS) is the source of truth for the trader's current order state. Orders are not simple — they have complex lifecycles: submitted, acknowledged, partially filled (multiple times), modified, cancelled, rejected, or expired. The OMS tracks every order's complete lifecycle and maintains consistency between the trader's intended positions and the actual fills received. Without an accurate OMS, the trader cannot know their true position, cannot manage risk properly, and cannot reconcile with the broker at end of day.

## Properties
- **Complete lifecycle tracking** — every state transition for every order is recorded: new → pending → partially_filled → filled/cancelled/rejected
- **Multi-venue consolidation** — orders across all trading venues are tracked in a single system; the OMS provides the consolidated view
- **Real-time updates** — order state must reflect current reality; a fill that is not recorded is a ghost position
- **Reconciliation support** — end-of-day reconciliation against broker confirms that OMS records match actual fills
- **Audit trail** — complete, immutable record of all order activity; required for regulatory compliance and post-trade analysis

## Behavior
```
Given: a continuous stream of order events from all venues (submissions, acknowledgments, fills, cancels)
Apply: maintain state machine for each order: pending → open → partial → complete/cancelled/rejected
       compute current position from aggregate fills; detect discrepancies
Yield: accurate, real-time order book state; consistent position calculations; complete audit trail
```

## Interactions
- **execute** — the OMS records each execute event and its resulting fill
- **cancel** — the OMS tracks cancel requests and their outcomes
- **book** — the OMS is the source from which the position book is derived
- **risk-system** — the OMS provides order data to the risk system for pre-trade and post-trade checks
- **execution-system** — the OMS and execution system are closely integrated; every order the execution system sends is tracked by the OMS

## Failure Modes
- **Fill duplication** — the OMS records a fill twice; position state overstates actual exposure
- **Fill missing** — a fill is not received by the OMS; position state understates actual exposure
- **State machine error** — an order transitions to an invalid state (e.g., filled after cancelled); state is inconsistent
- **Reconciliation failure** — OMS position does not match broker confirmation at end of day; discrepancy must be resolved before next session

## Composes Into
- **execution-system** — the OMS is the order tracking backbone of the execution system
- **risk-system** — the OMS feeds position data to the risk system
- **book** — the position book is derived from OMS fill data

## uncode.it Analog
**state** — The OMS is the state management system for orders: it maintains consistent, accurate state for every order through its complete lifecycle, just as a state machine maintains the current state of a computation through all possible state transitions. The OMS is the definitive state store; all other systems (risk, book, P&L) derive their state from the OMS, and any discrepancy between OMS state and reality is a system integrity failure.
