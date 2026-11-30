# SCENARIOS: event-bus
# ⚠️ HOLDOUT

## S1: Publish and subscribe
- const bus = eventBus(); let received; bus.subscribe("user.created", e => received = e); bus.publish("user.created", { name: "JL" }); await delay(10); received.name → "JL"

## S2: Multiple subscribers
- let a, b; bus.subscribe("test", e => a = e); bus.subscribe("test", e => b = e); bus.publish("test", 42); await delay(10); a → 42; b → 42

## S3: Wildcard subscription
- let events = []; bus.subscribe("user.*", e => events.push(e)); bus.publish("user.created", 1); bus.publish("user.deleted", 2); bus.publish("order.created", 3); await delay(10); events → [1, 2]

## S4: Unsubscribe
- let count = 0; const unsub = bus.subscribe("test", () => count++); bus.publish("test", 1); await delay(10); unsub(); bus.publish("test", 2); await delay(10); count → 1

## S5: Subscribe once
- let count = 0; bus.subscribeOnce("test", () => count++); bus.publish("test", 1); bus.publish("test", 2); await delay(10); count → 1

## S6: Request-reply
- bus.subscribe("ping", req => bus.publish(req.replyTopic, "pong")); const response = await bus.request("ping", {}, 1000); response → "pong"
- (Rewritten 30 Nov 2026 to the one way every language answers a request: the handler is given the request with its reply topic and publishes the answer there. TypeScript and Go give `{ payload, replyTopic }`; Python gives the event, with `reply_topic`, and `bus.reply(event, answer)`. The scenario used to call a `reply` function no language had.)

## S7: Request timeout
- await bus.request("nobody-listening", {}, 100) → rejects with timeout

## S8: Persistent + replay
- const bus = eventBus({ persistent: true }); bus.publish("log", "a"); bus.publish("log", "b"); let replayed = []; bus.subscribe("log", e => replayed.push(e)); bus.replay("log"); await delay(10); replayed → ["a", "b"]

## S9: History
- bus.history("log", 10).length → 2

## S10: Dead letter
- const bus = eventBus({ maxRetries: 1, deadLetter: true }); bus.subscribe("fail", () => { throw "boom" }); bus.publish("fail", "msg"); await delay(100); bus.on("dead-letter") captures "msg"

## S11: Topics list
- bus.topics() includes "user.created", "log", etc.

## S12: Ordering within topic
- let order = []; bus.subscribe("seq", e => order.push(e)); bus.publish("seq", 1); bus.publish("seq", 2); bus.publish("seq", 3); await delay(10); order → [1, 2, 3]
