# SPEC: event-bus

## Purpose
Application-wide event system with routing, persistence, and replay. The "nervous system" organ — connects all cells and organs via events, with guaranteed delivery and ordering.

## Composed From (Level 3)
- `queue` — event buffering and guaranteed delivery
- `router` — event routing to handlers
- `store` — event log persistence
- `worker` — async handler execution
- `monitor` — event flow monitoring

## Interface (pseudocode)
```
eventBus(options?) → EventBus

Options:
  persistent: boolean (default false — store events for replay)
  maxRetries: number (handler retry on failure)
  deadLetter: boolean (undeliverable events captured)

bus.publish(topic, payload)          → void
bus.subscribe(topic, handler)        → unsubscribe
bus.subscribeOnce(topic, handler)    → unsubscribe
bus.request(topic, payload, timeout) → Promise<response>  (request-reply pattern)
bus.replay(topic, from?, to?)        → void  (re-emit historical events)
bus.history(topic, limit?)           → Event[]
bus.topics()                         → string[]
bus.on(event, fn)                    → unsubscribe

Events: 'publish', 'deliver', 'dead-letter', 'error'
```

## Behavior
- Publish-subscribe with topic-based routing
- Wildcard subscriptions: "user.*" matches "user.created", "user.deleted"
- Handlers execute asynchronously — publish doesn't wait for handlers
- Failed handlers retry up to maxRetries, then event goes to dead-letter
- Request-reply: publish expects exactly one response within timeout
- Persistent mode: all events stored chronologically for replay
- Replay re-emits events to current subscribers (for rebuilding state)
- Ordering guaranteed within a topic (not across topics)
- Multiple handlers per topic: all receive the event (fan-out)
- Events are immutable objects: { topic, payload, timestamp, id }
