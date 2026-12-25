# 041 · emitter

Level 2 (Compounds) · family: Observation · introduced 2026-03-03

## What it is

(the spec gives no purpose)

## Interface

#### `emitter() → emitter`
Create event emitter.
```
const evt = emitter()
```

#### `on(emitter, event, handler) → unsubscribe`
Listen for events.
```
on(evt, 'user:login', user => console.log(user)) → () => unsubscribe()
```

#### `emit(emitter, event, data) → void`
Emit event to all listeners.
```
emit(evt, 'user:login', userData)
```

#### `once(emitter, event, handler) → void`
Listen once, then auto-unsubscribe.
```
once(evt, 'ready', () => start())
```

## Built from

Imports no other brick.

## Used by

[cache](055-cache.md) (level 3), [monitor](057-monitor.md) (level 3), [pipeline](058-pipeline.md) (level 3), [queue](059-queue.md) (level 3), [state-machine](061-state-machine.md) (level 3), [worker](063-worker.md) (level 3), [api-gateway](064-api-gateway.md) (level 4), [auth-system](065-auth-system.md) (level 4), [bug-detector](066-bug-detector.md) (level 4), [data-pipeline](067-data-pipeline.md) (level 4), [event-bus](068-event-bus.md) (level 4), [notification-system](069-notification-system.md) (level 4), [task-engine](070-task-engine.md) (level 4).

A change here reaches 22 bricks in all. Beyond the ones above, through them: [agent](071-agent.md) (level 5), [cli-tool](072-cli-tool.md) (level 5), [kept-machine](096-kept-machine.md) (level 5), [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

17 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `emitter_calls_listeners_in_order`: Emit calls exactly the listeners of that event, in the order they subscribed.
- `emitter_event_without_listeners`: An event nobody listens to calls nobody and changes nothing.
- `emitter_other_events_are_not_called`: A listener of another event is not called.
- `emitter_only_subscribers_are_called`: Everyone called was subscribed: emit invents no listener.
- `emitter_once_listeners_are_gone_after`: After an emit, no once-only listener of that event is left.
- `emitter_once_is_not_called_twice`: A once-only listener is called the first time its event is emitted and not the second.
- `emitter_emit_keeps_the_rest`: An emit leaves every lasting listener, and every listener of another event, where it was.
- `emitter_emit_only_removes`: Emitting never adds a listener and never reorders them.
- `emitter_unsubscribed_is_gone`: After unsubscribing, that listener is gone.
- `emitter_unsubscribed_is_never_called`: Once unsubscribed, a listener is never called again, whatever is emitted and however often.
- `emitter_unsubscribe_touches_no_one_else`: Unsubscribing changes nothing for an event the removed listeners did not listen to: the same listeners are called, in the same order.
- `emitter_cleared_calls_nobody`: With no listeners, nothing is ever called.
- `emitter_listener_count`: Subscribing a listener adds exactly one call to its own event.
- `emitter_wildcard_hears_every_event`: A listener of every event is told about each event, whatever its name.
- `emitter_nobody_is_called_twice`: Nobody is called twice for one event: a listener of every event is told once, not once as a listener of that event and once more as a listener of all.
- `emitter_wildcard_comes_after`: A listener of every event, added last, is called last: after the listeners already there, in their order.
- `emitter_without_wildcards`: With no listener of every event, emit calls exactly the listeners of that event.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/emitter` |
| Python | `implementations/python/level-2/emitter` |
| Go | `implementations/go/level-2/emitter` |
| Rust | `implementations/rust/level-2/src/emitter.rs` |
| lunna | `implementations/lunna/level-2/emitter.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/emitter` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/emitter_diff.py`, 300 cases.

## Faults found

19 rows in `BUGS.md`: 10 failed the spec as it stood, 8 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 120 to 127, 470, 769 to 774, 822, 834, 844 to 845.

## Spec

`specs/level-2/emitter/SPEC.md`, `specs/level-2/emitter/SCENARIOS.md`
