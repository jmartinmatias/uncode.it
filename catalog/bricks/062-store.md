# 062 · store

Level 3 (Components) · family: State · introduced 2026-03-03

## What it is

Immutable state container with subscriptions and computed values. The "single source of truth" cell: holds application state, notifies on changes, supports derived state.

## Interface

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

## Built from

Imports, in the TypeScript code: [lens](044-lens.md) (level 2).

## Used by

[auth-system](065-auth-system.md) (level 4), [event-bus](068-event-bus.md) (level 4), [notification-system](069-notification-system.md) (level 4), [task-engine](070-task-engine.md) (level 4), [agent](071-agent.md) (level 5), [cli-tool](072-cli-tool.md) (level 5).

A change here reaches 12 bricks in all. Beyond the ones above, through them: [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

7 theorems in `proofs/lean/Uncode/Level3.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `store_stays_sound`: Whatever is done, the store is somewhere in its history and the history stays within its limit.
- `store_starts_sound`: A new store is sound when its limit is at least one.
- `store_set_is_the_state`: After a set the store is in the state set.
- `store_set_forgets_the_redo`: A set forgets what could be redone: a redo right after it changes nothing.
- `store_redo_takes_back_undo`: An undo that moves is taken back by a redo: the store is where it was.
- `store_undo_after_set`: A set followed by an undo is back in the state before it, when the history keeps at least two.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-3/store` |
| Python | `implementations/python/level-3/store` |
| Go | `implementations/go/level-3/store` |
| Rust | `implementations/rust/level-3/src/store.rs` |
| lunna | `implementations/lunna/level-3/store.lunna` |
| Reasoning pattern | `implementations/reasoning/level-3/store` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/store_diff.py`, 600 cases.

## Faults found

9 rows in `BUGS.md`: 4 failed the spec as it stood, 3 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 209 to 211, 418, 448, 453, 491, 501, 833.

## Spec

`specs/level-3/store/SPEC.md`, `specs/level-3/store/SCENARIOS.md`
