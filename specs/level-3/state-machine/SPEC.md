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
