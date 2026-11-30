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

## Rules proved (29 Nov 2026)
Proved in Lean (`store_*` in `proofs/lean/Uncode/Level3.lean`) on a model of the history: the
states the store has been in, oldest first, and where it is in them. The code is tested against
these rules, not proved. Subscribers, lenses, select and computed values are outside the model.
- **The store is always somewhere in its history, and the history stays within its limit.**
- **After a set the store is in the state set.**
- **A set forgets what could be redone:** a redo right after it changes nothing.
- **A redo takes back an undo.**
- **An undo right after a set is back in the state before it,** when the history keeps two or more.

### The code against the definition itself (29 Nov 2026)
`scripts/store_diff.py` runs the definitions, through Lean's interpreter
(`proofs/lean/diff/StoreDiff.lean`), beside the store in Python, TypeScript and Go: a history limit
of 1 to 5 and up to 16 sets, undos and redos. After every one, the state and how many times
subscribers have been told must agree (a set always tells; an undo or redo tells when it moves).
In the test suite: 600 cases, about 5,100 operations, all three agree. Three faults planted in the
Python store were caught: a set keeping what could be redone (141 of 600 cases disagreed), the
newest dropped at the limit instead of the oldest (128), an undo at the start still telling (546).

### Fixed (29 Nov 2026, each reproduced before the fix)
- **Python: concurrent updates were lost.** The store had no lock: four threads each adding 1
  twenty thousand times lost 9,600 to 17,900 of the 80,000 updates, in each of five trials. Every
  change now holds a lock (reentrant, so a subscriber may change the store); none is lost.
- **Python had no history limit,** which this spec describes. `store(initial, max_history=n)` keeps
  the newest n states; left out, the history has no limit, as in TypeScript.

### Go: calls on the store inside its own transaction (fixed 30 Nov 2026)
A transaction that called `Get`, `Set`, `Update`, `SetWith` or `Transaction` on the same store
waited for ever: `Transaction` held the store's lock while it ran the function, and Go's lock is
not reentrant. Now the goroutine inside the transaction is let through and every other goroutine
waits until the transaction ends; the transaction is still one history entry and one notification,
also when the function panics. Go has no way to name a goroutine but its stack header, which is
what the store reads, only while a transaction is open. A goroutine the function starts is another
goroutine: the function must not wait for one that uses the store.

### Still different between languages
- **The history limit:** none by default in Python and TypeScript, 100 by default in Go.
- **`history()`:** Python and TypeScript give every state kept, those that could still be redone
  included; Go gives the states up to the current one.

### The holdout scenarios against the code (29 Nov 2026)
Run against TypeScript and Python: S8 found the Python fault fixed above (row 453). TypeScript's
`transaction(fn)` gives fn the state and keeps what fn returns, as this file's interface says; S8 calls
`update` on fn's argument, which works only on the store itself (and then is told once). S5 and S6 use
`lens.path`, which only Go has (see the lens spec).
