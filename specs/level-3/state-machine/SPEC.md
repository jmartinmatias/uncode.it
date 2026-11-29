# SPEC: state-machine

## Purpose
Manage explicit state transitions with guards and effects. The "workflow engine" cell — ensures only valid transitions happen, with side effects on entry/exit.

## Composed From (Level 2)
- `matcher` — route events to transitions
- `result` — transition success/failure
- `emitter` — notify on state changes
- `validator` — guard conditions on transitions

## Interface (pseudocode)
```
stateMachine(config) → Machine

Config:
  initial: string (starting state)
  states: {
    [stateName]: {
      on: { [event]: target | { target, guard?, action? } }
      entry?: (context) → void
      exit?: (context) → void
    }
  }
  context?: object (extended state — mutable data alongside state)

machine.send(event, payload?)  → Result<State, Error>
machine.state()                → string (current state name)
machine.context()              → object (current context)
machine.matches(state)         → boolean
machine.can(event)             → boolean (is this transition valid?)
machine.on(event, handler)     → unsubscribe (listen to transitions)
machine.reset()                → void (back to initial state + context)
```

## Behavior
- Only defined transitions are allowed — sending invalid events returns error
- Guards: if guard(context, payload) returns false, transition is rejected
- Actions: action(context, payload) runs during transition, can modify context
- Entry/exit effects run on state change — exit old state, then enter new state
- Context is mutable state that travels with the machine (counters, data, etc.)
- Emits events: 'transition' with { from, to, event } on every state change
- `can(event)` checks both that transition exists AND guard passes
- Deterministic: same state + event + context = same result
- Serializable: machine.toJSON() → { state, context } for persistence
- Restorable: stateMachine(config, savedState) to resume


## Rules proved (24 Nov 2026)
Proved in Lean about a model (`machine_*` in `proofs/lean/Uncode/Level3.lean`): a table that says, for each state and event, where the machine goes, under which guard and with which action, plus what leaving and entering a state does to the context. The code is tested against these rules, not proved. Effects on the outside world, listeners, and effects that fail halfway are outside the model.

- **`can` and `send` never disagree.** An event is accepted exactly when `can` says so.
- **A refused event changes nothing:** not the state, not the context.
- **Only arrows of the table are taken.** An accepted event has an arrow from the current state, its guard passed, and the machine is at that arrow's target.
- **On an accepted event the context changes in this order:** leave the old state, do the arrow's action, enter the new state.
- **A machine that starts in a defined state is in a defined state after any events whatever**, when every arrow points at a defined state.
- **A run can be stopped and resumed** at any point without changing where it ends. This is what save and restore rest on.
- **A state with no arrows out is final:** the machine stays there, context and all.
- **Every notice is an arrow that was really taken**, and there is never more than one notice per event sent.
- **With no guards, where the machine goes does not depend on the context.**

"Deterministic: same state + event + context = same result" is true of the model by construction, since `send` is a function; it is not a separate theorem.

### The code against the definition itself (29 Nov 2026)
The rules are proved about `Uncode.L3.mSend`. `scripts/machine_diff.py` runs that very definition on
one fixed table (three states, five events, guards, actions, and entry and exit steps that do not
commute, so their order shows), through Lean's interpreter (`proofs/lean/diff/MachineDiff.lean`),
and the same table in Python, TypeScript and Go. In the test suite: 400 random event lists, about
2,700 events; every event is accepted or refused alike and leaves the same state and context, in
all three languages. Go is compared from the state after its starting entry step (see "still
different" below); everything after that agrees. Two faults planted in the Python machine were
caught: the action run before the exit step (333 of 400 cases disagreed), and no exit and entry on
an arrow back to the same state (227). Not part of it: payloads, failing effects, notices, reset.

### Effects that can fail (rules added 25 Nov 2026)
The rules above are about effects that always work. Reading the code found that an effect failing halfway left half a move behind. A second model gives each effect a way to fail, and three rules say what then holds:
- **A move happens whole or not at all.** After an event the machine is exactly as it was, or it is at the arrow's target with all three effects done, in order.
- **An effect that fails changes nothing:** whichever of leaving, the action or entering fails, the machine has the state and the context it had.
- **When no effect ever fails this is the machine of the rules above.**

What an effect did to the outside world before failing is outside the model, and is not undone.

### What the pseudocode leaves open (added after the second outside use, 25 Nov 2026)
In Python (`uncode.state_machine`, or `brick(3, "state-machine")`):
- `state_machine(initial, states, context=None, saved=None)`. `states` is `{state: {"on": {event: arrow}, "entry": f, "exit": f}}`.
- An arrow is a target state's name, or `{"target": name, "guard": g, "action": a}`. A guard and an action are called with `(context, payload)`; `entry` and `exit` with `(context)`.
- **One arrow per event per state.** A list of guarded arrows for one event is refused as "not well formed". For "go here, unless..." use two events and ask `can(event)` first.
- `send(event, payload=None)` gives `Ok(new state)` or `Err(reason)`; it does not raise. `if m.send(event):` is true exactly when the event was accepted (an `Err` is a no, since 25 Nov 2026).
- `to_json()` gives `{"state", "context"}`; pass it back as `saved=` to resume. Nothing saves it for you.
- **Keeping a machine next to a keeper log.** Two files cannot be written together. Let the log be the truth: save the machine after a whole step, and on restart read what happened inside the step from the log's statuses, so that a crash cannot count a failure twice. `examples/agent-harness/` does this.

### Where the scenarios and this file pull apart
Scenario S5 writes `m.context().ready = true` and expects the next `send` to see it. This file says the context is mutable and does not say whether `context()` hands out the machine's own data or a copy. TypeScript and Go hand out a copy, so S5 cannot work there as written; Python hands out the machine's own dict.

### Fixed (each was reproduced before the fix)
- **Go: the context was copied only at its top level** (29 Nov 2026). A map, slice or pointer inside it was shared by the configuration, the live context, the one `Reset` went back to, the one a failed move went back to, and `Snapshot`: after two increments of a counter held in a map, `Reset` kept 2 and the configuration's own map said 2; a move that failed after its action changed the map kept the change; a snapshot changed with the machine. Each is now a deep copy, as TypeScript and Python made already.
- **TypeScript: names such as `toString` and `constructor` counted as defined states and events.** `can("toString")` said yes; an arrow to `"toString"` moved the machine into a state that does not exist; `initial: "constructor"` was accepted. Only a configuration's own entries count now.
- **TypeScript and Python: `can` said yes and `send` then failed** for an arrow that points at a state the configuration does not define. Both now ask the same questions.
- **Go: an arrow to an undefined state was taken.** The machine moved there and every later event failed. It is now refused and the machine stays where it was.
- **TypeScript and Python: an effect that failed left half a move behind.** A failing action came out as an exception after the exit effect had already run on the context; a failing entry left the machine in the new state with no notice. A move now happens whole or not at all: the state and the context are put back and `send` returns the error.
- **Go: a guard or effect that panicked left the machine locked for ever.** Every later call hung. The lock is now always released, the machine is put back, and `ErrEffectFailed` comes out.
- **TypeScript and Python: there was no way to resume from a saved state**, which this file promises ("Restorable"). `stateMachine(config, saved)` and `state_machine(..., saved=...)` now do it, and refuse a saved state the configuration does not define.
- **TypeScript: the context was copied through JSON**, so a date became text and NaN became null. It is now copied as it is.

### Choices made where this spec was silent
- **A failing effect puts the machine back, but cannot undo what the effect did outside.** If `exit` sent an email and `entry` then failed, the email is sent and the machine is back in the old state.
- **A guard that fails with an error refuses the event.** `can` says no, `send` returns an error.

### Still different between languages, not changed
- **Go runs the `Entry` of the initial state when the machine is created and on `Reset`; TypeScript and Python do not.**
- **Go does not check that `Initial`, or a restored state, is defined; TypeScript and Python refuse.**
- **Go's guard and effects see only the context, not the event's payload.**
- **In Go, an effect that calls back into the machine it belongs to waits for ever**, because the machine is locked while effects run.
- **Go notifies listeners when a guard blocks an event (`OnGuardBlock`); the others do not.**

Rust and lunna hold the model: a machine is a plain value, and `send` gives the next one.
