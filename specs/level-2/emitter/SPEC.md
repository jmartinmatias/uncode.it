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


## Rules proved (24 Nov 2026)
Proved in Lean about a model (`emitter_*` in `proofs/lean/Uncode/Level2.lean`): the listeners are a list in the order they subscribed, each with a number, an event and a once-only mark. The code is tested against these rules, not proved. What a listener does while it is being called (subscribe, unsubscribe, emit again) is outside the model; the tests cover the one case that mattered, a once-only listener that emits from inside.

- **Emit calls exactly the listeners of that event, in the order they subscribed.** Listeners of other events are not called, and nobody is called who did not subscribe.
- **An event nobody listens to calls nobody and changes nothing.**
- **A once-only listener is called the first time its event is emitted and not the second.** After an emit, no once-only listener of that event is left.
- **An emit only removes once-only listeners.** Everyone else stays, in the same order.
- **Once unsubscribed, a listener is never called again**, whatever is emitted and however often. Unsubscribing touches no one else, and doing it twice changes nothing more.
- **With no listeners, nothing is ever called.** Subscribing adds exactly one to the count for that event.

- **A listener of every event (the wildcard) is told about each event, once**, after the listeners of that event, in the order the wildcard listeners subscribed (added 25 Nov 2026). Nobody is called twice for one event, whatever the event is named. With no wildcard listeners, emit calls exactly the listeners of the event. Held to this: Python (`emit` and `emit_async`, which must tell the same listeners in the same order) and Go. TypeScript has no wildcard.

### What the scenarios add
SCENARIOS.md asks for more than this file: `off`, a wildcard `"*"`, `listeners`, `clear`, and "a handler that throws does not stop the others". They do not contradict this file. No language has all of them: see below.

### Fixed (each was reproduced before the fix)
- **TypeScript: a listener that threw stopped the others**, and the error came out of `emit`. Every listener is now told; a new `emitter({ onError })` option receives the error, and without it the error is dropped, as in Go.
- **TypeScript: the same function subscribed twice counted as one listener**, was called once, and one unsubscribe removed both. Each subscription is now its own, as in Python and Go.
- **TypeScript and Go: `off(event, handler)` did not find a handler registered with `once`**, so it still ran.
- **Python: a once-only listener that emitted its own event from inside was called again and again** (five times in the test, without end in general). The same in `emit_async`. It is now unsubscribed before it is called.
- **Python: unsubscribing after `off` left a ghost event** in `list_events`, with no listeners.
- **Python: `emit_async` did not wait for async work handed back by a plain function**; the work never ran.
- **Python: `emit_async` did not tell the wildcard listeners.**
- **Go: emitting an event named `"*"` called the wildcard listeners twice.**

Found on 25 Dec 2026, while running the Lean definition beside the code (`scripts/emitter_diff.py`), all in Python:
- **`on_any` listeners were looked up after the event's own listeners had run**, so one added or removed by them was told, or not told, wrongly.
- **`off` did not find a method of an object.**
- **`emit_async(event, None)` counted as "no data"**, where `emit(event, None)` passes None.
- **`emit` with no data gave an `on_any` listener a private marker.** It gives None, as `emit_async` did.
- **`TypedEmitter.emit` with no data called the listener with None.** It calls it with no argument, as `Emitter` does, and says no more that the marker is of the wrong type when the function `emit` is used. A listener that needs an argument now fails when there is no data, as it does with `Emitter`: the log says so, and the others are told. Give it a default (`def ready(data=None)`), or emit None: a None that is given is passed on, and not checked.

And in Go:
- **`Off` with a handler took out other listeners too:** all closures of a loop, or one method of every object. It takes out the function it is given and nobody else.

### Choices made where this spec was silent
- **TypeScript drops a listener's error unless `onError` is given.** Python writes it to the log; Go drops it.
- **A listener may be async (TypeScript, Python); `emit` does not wait for it** (25 Dec 2026). Its error goes where any listener's error goes. Until then, in TypeScript, an async listener that rejected ended the whole program, and in Python it never ran. In Python it needs a running event loop; without one the log says it did not run. `emit_async` waits. The bricks that keep a list of listeners of their own (the store, and twelve of levels 7 to 10) do the same in both languages: in TypeScript they drop the error, in Python they log it. In Python these ran no async listener until later the same day; `implementations/python/test_async_listeners.py` tries each of them.
- **An emit tells those who were subscribed when it started.** A listener removed by an earlier listener during the same emit is still told that once; a listener added during an emit is told from the next one. All three languages did this, except Python's `on_any` until 25 Dec 2026.

### Still different between languages, not changed
- **Wildcard:** Go tells `"*"` listeners about every event, passing the event name and the data together. Python has `on_any` for that; `on("*")` there is an ordinary event. TypeScript has no wildcard.
- **TypeScript has no `listeners` and its `off` needs a handler; Go's `Once` returns no unsubscribe function.**
- **Emitting with no data:** Python calls the listener with no argument; TypeScript and Go pass an empty value.
- **A function made anew is another function to `off`,** which then takes out nobody. In TypeScript that is every method bound again; Python knows a method of an object. Go knows a method taken through a pointer (`p.Handle`), and not a method with a value receiver, one taken through an interface or inside a generic function, or a closure: Go gives those no identity. Keep such a function in a variable and give the same one to `On` and `Off`, or use the function `On` gives back.

Rust and lunna hold the model. In Rust `emit` gives back the numbers of the listeners to call, in order, and the caller runs them.
