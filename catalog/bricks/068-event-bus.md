# 068 · event-bus

Level 4 (Systems) · family: Systems · introduced 2026-03-03

## What it is

Application-wide event system with routing, persistence, and replay. The "nervous system" organ: connects all cells and organs via events, with guaranteed delivery and ordering.

## Interface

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

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [queue](059-queue.md) (level 3), [store](062-store.md) (level 3).

## Used by

[agent](071-agent.md) (level 5), [cli-tool](072-cli-tool.md) (level 5), [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [factory](076-factory.md) (level 6).

A change here reaches 8 bricks in all. Beyond the ones above, through them: [evolver](075-evolver.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

9 theorems in `proofs/lean/Uncode/Level4.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `bus_exact_matches_only_itself`: A pattern without wildcards matches its own topic and nothing else.
- `bus_star_is_one_part`: `a.*` matches `a.x` for any part `x` that is not empty, and nothing else: not `a`, not `a.x.y`.
- `bus_double_star_is_one_part_or_more`: `a.**` matches `a` followed by one part or more, none empty, and nothing else.
- `bus_retry_then_dead_letter`: A handler that fails `k` times is delivered after `k + 1` tries when `k ≤ maxRetries`; else the event goes to the dead letter after `maxRetries + 1` tries.
- `bus_fanout_in_order`: Fan-out in order: what a subscription receives is every published event that matches it, in the order published (only the first, for a one-event subscription), whatever the others do.
- `bus_once_at_most_one`: A one-event subscription receives at most one event.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-4/event-bus` |
| Python | `implementations/python/level-4/event-bus` |
| Go | `implementations/go/level-4/event-bus` |
| Rust | `implementations/rust/level-4/src/event_bus.rs` |
| lunna | `implementations/lunna/level-4/event_bus.lunna` |
| Reasoning pattern | `implementations/reasoning/level-4/event-bus` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/event_bus_diff.py`, 800 cases.

## Faults found

21 rows in `BUGS.md`: 13 failed the spec as it stood, 6 were choices where the spec was silent, 0 were missing parts, 2 were wrong statements in the spec. Rows 255 to 264, 465 to 466, 493, 500 to 501, 528, 715, 744, 765, 782 to 783.

## Spec

`specs/level-4/event-bus/SPEC.md`, `specs/level-4/event-bus/SCENARIOS.md`
