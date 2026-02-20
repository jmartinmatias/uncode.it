# SPEC: emitter

## Purpose
Publish-subscribe event system. Register handlers for named events, emit events to trigger them. The "message bus" protein — decouples producers from consumers.

## Composed From (Level 0-1)
- `map` (Level 1) — transform event data
- `filter` (Level 1) — selective listening
- `tap` (Level 1) — side-effect handlers
- `split` (Level 1) — fan-out to multiple handlers

## Interface (pseudocode)
```
emitter()

emitter.on(event, handler)    → unsubscribe function
emitter.once(event, handler)  → unsubscribe function
emitter.emit(event, data)     → void
emitter.off(event, handler?)  → void  (remove specific or all handlers)
emitter.listeners(event)      → handler[]
emitter.clear()               → void  (remove all handlers for all events)
```

## Behavior
- `on` registers a handler, returns an unsubscribe function
- `once` registers a handler that auto-removes after first call
- `emit` calls all handlers for that event synchronously, in registration order
- Handlers receive the emitted data as argument
- `off` with handler removes that specific handler; without removes all for that event
- If a handler throws, remaining handlers still execute (error is captured, not propagated)
- Emitting with no registered handlers: no-op (no error)
- Wildcard: emitter.on("*", handler) — receives ALL events, handler gets (event, data)
- Event names are strings
- Composable: emitter is an object, but handlers are plain functions
