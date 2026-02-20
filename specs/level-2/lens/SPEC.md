# SPEC: lens

## Purpose
Composable getter/setter for nested immutable data. Focus on a specific part of a structure, read it or update it without mutating the whole. The "surgical update" protein.

## Composed From (Level 0-1)
- `pipe` (Level 1) — chain lenses for deep access
- `guard` (Level 1) — validate paths exist
- `clone` (Level 0) — ensure immutability on set
- `if-then` (Level 1) — conditional access

## Interface (pseudocode)
```
lens(getter, setter) → Lens<S, A>

Where:
  getter: S → A                    (extract focused value from structure)
  setter: (value: A, structure: S) → S  (return new structure with value updated)

lens.get(structure)           → A
lens.set(value, structure)    → S     (new structure, original unchanged)
lens.modify(fn, structure)    → S     (apply fn to focused value, return new structure)
lens.compose(otherLens)       → Lens  (chain: focus deeper)

Convenience:
  lens.prop(key)              → Lens  (focus on object property)
  lens.index(n)               → Lens  (focus on array index)
  lens.path('a.b.c')          → Lens  (focus on deep path)
```

## Behavior
- `get` extracts the focused value from the structure
- `set` returns a NEW structure with the focused value replaced — original unchanged
- `modify` is sugar for: set(fn(get(structure)), structure)
- `compose` chains two lenses: lens1.compose(lens2) focuses lens2 within lens1's focus
- `prop` creates a lens for a single property: lens.prop('name').get({name: "JL"}) → "JL"
- `path` creates a composed lens from dot-separated path
- `index` creates a lens for an array position
- Immutable: set/modify NEVER mutate the original structure
- Deep updates create new objects only along the path (structural sharing)
- If path doesn't exist on get: returns undefined
- If path doesn't exist on set: creates the intermediate structure
