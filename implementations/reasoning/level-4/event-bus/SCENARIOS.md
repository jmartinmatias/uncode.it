# Event-Bus — Scenarios

Behavioral scenarios that any implementation of event-bus must satisfy.

---

## S1: publish(event) delivers to all subscribers of that event type
Input/Given: Two subscribers registered for event type "order.created"; publish({type: "order.created", ...}) called.
Expected: Both subscribers receive the event.
Must NOT: Deliver to only one subscriber; deliver to subscribers of a different event type.

---

## S2: No subscribers → publish is no-op
Input/Given: No subscribers registered for event type "payment.failed"; publish({type: "payment.failed"}) called.
Expected: The call completes without error; no side effects.
Must NOT: Throw an exception; return Err when there are no subscribers.

---

## S3: subscribe(event, fn) — fn called on every subsequent publish
Input/Given: fn subscribed to "order.created"; publish called three times with that event type.
Expected: fn is called exactly three times, once per publish.
Must NOT: Call fn for events published before the subscription; call fn more than once per publish.

---

## S4: unsubscribe removes fn — fn not called after removal
Input/Given: fn subscribed then unsubscribed from "order.created"; publish called after unsubscribe.
Expected: fn is not called.
Must NOT: Call fn after it has been unsubscribed; unsubscribe a different fn.

---

## S5: Event delivery order matches publish order for a given subscriber
Input/Given: Events E1, E2, E3 published in that order to a single subscriber fn.
Expected: fn receives E1 before E2, and E2 before E3.
Must NOT: Deliver events out of publish order to the same subscriber.
