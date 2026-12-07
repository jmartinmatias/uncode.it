# 061 · state-machine

Level 3 (Components) · family: State · introduced 2026-03-03

## What it is

Manage explicit state transitions with guards and effects. The "workflow engine" cell — ensures only valid transitions happen, with side effects on entry/exit.

## Interface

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

## Built from

Imports, in the TypeScript code: [emitter](041-emitter.md) (level 2), [result](049-result.md) (level 2).

## Used by

[api-gateway](064-api-gateway.md) (level 4), [bug-detector](066-bug-detector.md) (level 4), [task-engine](070-task-engine.md) (level 4), [agent](071-agent.md) (level 5), [kept-machine](096-kept-machine.md) (level 5).

A change here reaches 11 bricks in all. Beyond the ones above, through them: [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

12 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `machine_can_agrees_with_send`: `can` and `send` never disagree: an event is accepted exactly when `can` says so.
- `machine_refused_changes_nothing`: A refused event changes nothing: not the state, not the context.
- `machine_only_defined_moves`: Only arrows of the table are taken: an accepted event has an arrow from the current state, its guard passed, and the machine is now at that arrow's target.
- `machine_exit_then_action_then_entry`: On an accepted event the context is changed in this order: leave the old state, do the arrow's action, enter the new state.
- `machine_stays_in_known_states`: If every arrow of the table points at a known state, a machine that starts in a known state is in a known state after any events whatever.
- `machine_run_can_be_resumed`: Running two lists of events one after the other is running them joined: a machine can be stopped and picked up again at any point without changing where it ends.
- `machine_no_way_out_is_final`: A state with no arrows out is final: the machine stays there, context and all, whatever is sent.
- `machine_every_notice_is_a_move`: Every notice is an arrow of the table that was really taken, and there is never more than one notice per event sent.
- `machine_without_guards_ignores_the_context`: With no guards, where the machine goes does not depend on the context: the states it passes through are decided by the events alone.
- `machine_whole_move_or_none`: A move happens whole or not at all: after an event the machine is exactly as it was, or it is at the arrow's target with all three effects done, in order.
- `machine_a_failed_effect_changes_nothing`: An effect that fails changes nothing: whichever of leaving, the action or entering fails, the machine is in the state it was in, with the context it had.
- `machine_effects_that_never_fail_are_send`: When no effect ever fails this is the machine of the rules above: nothing was added but the way out for a failure.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/state-machine` |
| Python | `implementations/python/level-3/state-machine` |
| Go | `implementations/go/level-3/state-machine` |
| Rust | `implementations/rust/level-3/src/state_machine.rs` |
| lunna | `implementations/lunna/level-3/state_machine.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/state-machine` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/machine_diff.py`, 400 cases.

## Faults found

9 rows in `BUGS.md`: 5 failed the spec as it stood, 3 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 167 to 174, 449.

## Spec

`specs/level-3/state-machine/SPEC.md`, `specs/level-3/state-machine/SCENARIOS.md`
