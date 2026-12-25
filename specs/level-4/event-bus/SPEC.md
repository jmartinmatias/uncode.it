# SPEC: event-bus

## Purpose
Application-wide event system with routing, persistence, and replay. The "nervous system" organ: connects all cells and organs via events, with guaranteed delivery and ordering.

## Composed From (Level 3)
- `queue`: event buffering and guaranteed delivery
- `router`: event routing to handlers
- `store`: event log persistence
- `worker`: async handler execution
- `monitor`: event flow monitoring

## Interface (pseudocode)
```
eventBus(options?) → EventBus

Options:
  persistent: boolean (default false: store events for replay)
  maxRetries: number (handler retry on failure)
  deadLetter: boolean (undeliverable events captured)

bus.publish(topic, payload)          → void
bus.subscribe(topic, handler)        → unsubscribe
bus.subscribeOnce(topic, handler)    → unsubscribe
bus.request(topic, payload, timeout) → Promise<response>  (request-reply pattern; timeout in ms, in Python in seconds)
bus.replay(topic, from?, to?)        → void  (re-emit historical events)
bus.history(topic, limit?)           → Event[]
bus.topics()                         → string[]
bus.on(event, fn)                    → unsubscribe

Events: 'publish', 'deliver', 'dead-letter', 'error'
```

## Behavior
- Publish-subscribe with topic-based routing
- Wildcard subscriptions: "user.*" matches "user.created", "user.deleted"
- Handlers execute asynchronously: publish doesn't wait for handlers
  - Python (decided 30 Nov 2026): with an event loop running, a plain handler runs after `publish` has returned, like an async one; with no loop it runs in `publish`, since nothing could run it later. `settle()` waits for the plain handlers, `flush()` for all. The bricks that own a bus (agent, cli-tool, web-service, council, evolver, factory) end each async operation with `settle()`, so whoever awaited the operation finds its plain listeners told.
- Failed handlers retry up to maxRetries, then event goes to dead-letter
- Request-reply: publish expects exactly one response within timeout
  - A request is delivered as `publish` delivers: after the subscription's earlier events, tried again, then the dead letter. The timeout holds whatever the handlers do (25 Dec 2026; until then Python ran them inside `request`, once each, and a slow one held the caller past it). In Python nothing waits for a request: several at once run side by side, and a handler may make a request that comes back to itself. In TypeScript and Go a subscription handles requests one after another, like events, so such a request ends with its timeout
- Persistent mode: all events stored chronologically for replay
- Replay re-emits events to current subscribers (for rebuilding state)
- Ordering guaranteed within a topic (not across topics)
- Multiple handlers per topic: all receive the event (fan-out)
- Events are immutable objects: { topic, payload, timestamp, id }
  - The event itself is: Python and TypeScript refuse a change, Go hands each handler a copy. What the payload points to is shared by every handler

## Rules proved (29 Nov 2026)
Proved in Lean (`bus_*` in `proofs/lean/Uncode/Level4.lean`) on a model: a topic is the list of its
parts between dots; subscriptions are numbered, some for one event; how often a handler fails on an
event is given. Request-reply, replay windows and history are outside the model. The code is tested
against these rules.
- **A pattern without wildcards matches its own topic and nothing else.**
- **`*` is exactly one part, `**` one part or more; a part a star stands for is never empty;** any other text, a star in it or not, is literal.
- **Fan-out in order:** a subscription gets every published event that matches it, in the order
  published, whatever the other subscriptions do; **a one-event subscription gets at most one,** the first that matches.
- **A handler that fails `k` times is delivered after `k + 1` tries when `k ≤ maxRetries`;** otherwise the event goes to the dead letter after `maxRetries + 1` tries.

### The code against the definition itself (29 Nov 2026)
`scripts/event_bus_diff.py` runs the definition, through Lean's interpreter
(`proofs/lean/diff/EventBusDiff.lean`), beside the bus in Python, TypeScript and Go, with up to four
subscriptions (patterns with `*`, `**`, literal stars, some for one event), eight events on topics
with empty parts, and handlers that fail a given number of times. What each subscription received,
in order, with its tries and whether it was delivered or dead-lettered, must agree. In the test
suite: 800 cases (1602 deliveries), all three agree. On the code as it was before this round, Python
disagreed in 549 cases and TypeScript in 125 (Go's old bus had no way to wait for its deliveries
and was checked by hand: its faults are rows 257, 261 and 262). Five faults planted in the Python bus
were caught: `*` taking several parts (279 of 800 disagreed), `**` taking no part (279), one try too
few (483), a one-event subscription kept (91), an empty part fitting a star (96).

### Fixed (29 Nov 2026, reproduced before the fix)
- **Python: a plain handler was never tried again.**
- **TypeScript: a retried event could arrive after a later one,** and the `deliver` and `dead-letter` notices named the wrong event.
- **Python: async deliveries were not kept in order.**
- **Go: `Publish` waited for every handler.** Eight existing Go tests now call `Flush` before they look.

### Choices made where this spec was silent (29 Nov 2026)
- **The wildcard rule above, in all three** (Python had `fnmatch`, Go no `**`).
- **A one-event subscription takes the first event that matches,** whether its handler then succeeds or not.
- **Replay delivers as publish does** (tried again, then the dead letter), and `replay` and `history` take a pattern.
- **A replayed event counts for a one-event subscription** like a published one: it takes the first that matches (25 Dec 2026).
- **`deadLetters()` (Python `get_dead_letter()`, Go `DeadLetters()`) gives the events that failed every try** (TypeScript's added 25 Dec 2026).
- **`flush()` (Python, TypeScript) and `Flush()` (Go) wait for the deliveries started so far** (added).
- TypeScript no longer runs deliveries on the level-3 worker: one queue per subscription keeps the order; the worker had none.

### Open
- (Row 264, Python's `publish` and plain handlers, was decided on 30 Nov 2026: see Behavior above.)
- Defaults still differ: `maxRetries` 0 in TypeScript, 3 in Python and Go; the dead letter off in TypeScript and Go, on in Python.

### The holdout scenarios against the code (29 Nov 2026)
Run against TypeScript: S1-S5 and S7-S12 pass. S6 does not, in any language as written: its handler is
called with `(payload, reply)` and answers with `reply("pong")`. The three languages answer a request
three ways. Python: the handler's return value is the reply. TypeScript and Go: the handler gets
`{ payload, replyTopic }` and publishes the answer to `replyTopic`. **Decided 30 Nov 2026: the reply topic, in all three.** Python's request now carries `reply_topic` and has `bus.reply(event, answer)`; its older way, the handler's return value when it is not None, still works. S6 is rewritten to it.

**A reply always wins over a return value (6 Dec 2026, Python).** Since 30 Nov a request could be
answered two ways at once: the return value of any subscriber, when not None, became the answer at
once, ahead of the handler that called `bus.reply`. A logger subscribed to `**` whose lambda returned
a number answered every request. Now a return value is kept aside until every matching handler has
run and the plain deliveries published so far, the reply among them, have settled; it is the answer
only if no reply came. Among return values, the first from a handler subscribed to exactly the
request's topic is taken; if there is none, the first from a handler subscribed to a pattern that
matches it.

**The topic matcher's work is the pattern's parts times the topic's parts (6 Dec 2026, all three).**
It tried every way of sharing the topic's parts out among the `**`s, one after another: in Python a
pattern of ten `**` against a topic of 26 parts that did not match took 2.4 seconds. The answers are
unchanged.
