# 044 · lens

Level 2 (Compounds) · family: Collections · introduced 2026-03-03

## What it is

(the spec gives no purpose)

## Interface

#### `lens(getter, setter) → lens`
Create lens (composable getter/setter).
```
lens(obj => obj.x, (obj, val) => ({ ...obj, x: val }))
```

#### `get(lens, obj) → value`
Get through lens.
```
get(lens, obj) → obj.x
```

#### `set(lens, obj, val) → obj`
Set through lens (immutable).
```
set(lens, obj, 5) → { ...obj, x: 5 }
```

#### `modify(lens, obj, fn) → obj`
Modify through lens (immutable).
```
modify(lens, obj, x => x + 1) → { ...obj, x: obj.x + 1 }
```

#### `compose(lens1, lens2) → lens`
Compose lenses for nested access.
```
compose(userLens, addressLens) → traverses user.address
```

## Built from

Imports no other brick.

## Used by

[store](062-store.md) (level 3).

A change here reaches 13 bricks in all. Beyond the ones above, through them: [auth-system](065-auth-system.md) (level 4), [event-bus](068-event-bus.md) (level 4), [notification-system](069-notification-system.md) (level 4), [task-engine](070-task-engine.md) (level 4), [agent](071-agent.md) (level 5), [cli-tool](072-cli-tool.md) (level 5), [web-service](073-web-service.md) (level 5), [council](074-council.md) (level 6), [evolver](075-evolver.md) (level 6), [factory](076-factory.md) (level 6), [federation](077-federation.md) (level 7), [genesis](078-genesis.md) (level 7).

## Rules proved

13 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `lens_modify_reads_back`: Modifying reads back as the function applied to what was there.
- `lens_modify_identity`: Modifying with "do nothing" changes nothing.
- `lens_modify_twice`: Two modifications in a row are one with both steps (holdout 4).
- `lens_set_is_modify_with_a_constant`: Setting is modifying with a function that ignores what was there.
- `lens_compose_keeps_the_laws`: Composing two well-behaved lenses gives a well-behaved lens: nesting keeps the laws (holdouts 2, 5).
- `lens_compose_reads_through`: A composed lens reads the inner part of the outer part.
- `lens_compose_is_associative`: Composition is associative: three lenses nest the same way however they are grouped.
- `lens_whole_is_neutral`: The lens that sees the whole is well-behaved and composing with it changes nothing.
- `lens_field_is_lawful`: A field lens is well-behaved.
- `lens_field_leaves_the_others`: Setting one field leaves every other field as it was.
- `lens_position_inside_the_list`: Inside the list, a position lens gives back what was set, keeps the length and leaves every other position as it was.
- `lens_position_outside_the_list`: Outside the list a set changes nothing, so the value set does not read back: the first lens law fails there.
- `lens_scenario_custom_lens_breaks_a_law`: The custom lens in the scenarios (read the number of items, write a separate count) is not well-behaved: what is set does not read back.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/lens` |
| Python | `implementations/python/level-2/lens` |
| Go | `implementations/go/level-2/lens` |
| Rust | `implementations/rust/level-2/src/lens.rs` |
| lunna | `implementations/lunna/level-2/lens.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/lens` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

5 rows in `BUGS.md`: 0 failed the spec as it stood, 3 were choices where the spec was silent, 0 were missing parts, 2 were wrong statements in the spec. Rows 141 to 145.

## Spec

`specs/level-2/lens/SPEC.md`, `specs/level-2/lens/SCENARIOS.md`
