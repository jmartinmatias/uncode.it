# emitter — Event Emission Patterns

## Core Operations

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

## Holdout Scenarios
1. Single listener
2. Multiple listeners
3. emit with data
4. once auto-unsubscribe
5. unsubscribe function
6. Same event multiple times
