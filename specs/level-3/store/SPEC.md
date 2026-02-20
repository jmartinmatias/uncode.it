# SPEC: store

## Purpose
Immutable state container with subscriptions and computed values. The "single source of truth" cell — holds application state, notifies on changes, supports derived state.

## Composed From (Level 2)
- `lens` — targeted state updates
- `emitter` — change notifications
- `option` — safe state access
- `stream` — state change stream

## Interface (pseudocode)
```
store(initialState) → Store<S>

store.get()                 → S              (current state)
store.get(lens)             → A              (focused read via lens)
store.set(newState)         → void           (replace entire state)
store.update(fn)            → void           (fn: S → S, immutable update)
store.update(lens, fn)      → void           (focused update via lens)
store.subscribe(fn)         → unsubscribe    (called on every change)
store.select(selectorFn)    → Stream<A>      (derived value stream, deduped)
store.computed(name, fn)    → A              (cached derived value)
store.transaction(fn)       → void           (batch updates, single notification)
store.history()             → S[]            (undo stack)
store.undo()                → void
store.redo()                → void
```

## Behavior
- Immutable: every set/update creates new state, old state preserved in history
- Subscribe notified on every state change (after update completes)
- Select emits only when selected value actually changes (shallow equality)
- Computed values are cached, recalculated only when dependencies change
- Transaction: multiple updates within fn → single subscriber notification at end
- Undo/redo: navigates history stack (configurable max history size)
- Lens integration: read and update deeply nested state without spread chains
- Thread-safe: concurrent updates are serialized
- Initial state is the first history entry
