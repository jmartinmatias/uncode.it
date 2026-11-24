# lens — Functional Optics

## Core Operations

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

## Holdout Scenarios
1. Simple get/set
2. Nested composition
3. Immutability
4. modify chains
5. Deep nesting


## Rules proved (24 Nov 2026)
Proved in Lean about a model (`lens_*` in `proofs/lean/Uncode/Level2.lean`): a lens is a pair of functions, `get` and `set`. The code is tested against these rules, not proved. That the original whole is untouched in memory is a fact about each language and is not in the model.

A lens is **well-behaved** when three laws hold. This file did not state them; they are the standard ones:
1. **You read back what you set:** `get(l, set(l, s, a)) = a`.
2. **Setting what is already there changes nothing:** `set(l, s, get(l, s)) = s`.
3. **The second of two sets wins:** `set(l, set(l, s, a), b) = set(l, s, b)`.

What is proved:
- **Composing two well-behaved lenses gives a well-behaved lens.** Nesting keeps the laws, however deep (holdouts 2 and 5). Composition is associative, and the lens that sees the whole is its neutral element.
- **`modify` reads back as the function applied to what was there.** Modifying with "do nothing" changes nothing; two modifies are one with both steps (holdout 4). `set` is `modify` with a function that ignores what was there.
- **A field lens is well-behaved**, and setting one field leaves every other field as it was.
- **A position in a list:** inside the list it reads back what was set, keeps the length and leaves the other positions alone. Outside the list a set changes nothing, so law 1 fails there, and nothing that keeps the list a list can mend that.
- **The custom lens in scenario S11 is not well-behaved.** It reads the number of items and writes a separate count, so what is set does not read back: `get` after `set(10)` gives 3. This is a theorem. `lens(getter, setter)` accepts any two functions; only you can make them fit.

### The scenarios use a different order
This file gives `set(lens, obj, val)` with a setter `(obj, val) => ...`. SCENARIOS.md gives `lens.prop("x").set(val, obj)` with a setter `(val, obj) => ...`, and adds `prop`, `path` and `index`. TypeScript and Python follow this file. Go has both: its generic lens follows this file and its map lens follows the scenarios, so one package has two orders.

### Fixed (each was reproduced before the fix)
- **TypeScript: setting a position outside the array damaged it.** Position 5 of a two-element array left three holes; position -1 or 0.5 hung a stray property on the array. A position is now a whole number inside the array; outside it, a set changes nothing, as in Go.
- **TypeScript: setting -0 over 0 was skipped as "already there"**, so -0 did not read back, against law 1.
- **Python: `key_lens` crashed when the dict held something that cannot be copied** (a lock, an open file). It now falls back to copying the dict itself.

### Still different between languages, not changed
- **Outside a list:** Python refuses with an IndexError; TypeScript and Go change nothing and say nothing.
- **A missing key on get:** Python raises KeyError; TypeScript gives undefined and Go nil.
- **Sharing:** TypeScript and Go copy only the path they change and share the rest with the original (scenario S9). Python's `key_lens` copies everything, deep; its tests assert that.
- **Setting through a part that is not a record** (`a.b` where `a` is text): Go replaces the text with a new record, TypeScript spreads the text into letters, Python raises. None of this is in the spec.
- **`path` exists only in Go.**

Rust holds the pair of functions with `compose`, and a position lens; lunna holds the model.
