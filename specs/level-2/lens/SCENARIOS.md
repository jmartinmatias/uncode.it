# SCENARIOS: lens
# ⚠️ HOLDOUT

## S1: prop get
- lens.prop("name").get({ name: "JL", age: 40 }) → "JL"

## S2: prop set — immutable
- const obj = { name: "JL", age: 40 }; const obj2 = lens.prop("name").set("Nestor", obj); obj2 → { name: "Nestor", age: 40 }; obj.name → "JL"

## S3: modify
- lens.prop("age").modify(x => x + 1, { name: "JL", age: 40 }) → { name: "JL", age: 41 }

## S4: compose — deep focus
- const l = lens.prop("address").compose(lens.prop("city")); l.get({ address: { city: "Waremme" } }) → "Waremme"

## S5: compose — deep set
- const l = lens.prop("address").compose(lens.prop("city")); l.set("Luxembourg", { address: { city: "Waremme", zip: "4300" } }) → { address: { city: "Luxembourg", zip: "4300" } }

## S6: path shorthand
- lens.path("a.b.c").get({ a: { b: { c: 42 } } }) → 42

## S7: path set
- lens.path("a.b.c").set(99, { a: { b: { c: 42, d: 1 } } }) → { a: { b: { c: 99, d: 1 } } }

## S8: index
- lens.index(1).get([10, 20, 30]) → 20
- lens.index(1).set(99, [10, 20, 30]) → [10, 99, 30]

## S9: Structural sharing
- const obj = { a: { x: 1 }, b: { y: 2 } }; const obj2 = lens.path("a.x").set(99, obj); obj2.b === obj.b → true (shared reference)

## S10: Missing path on get
- lens.path("a.b.c").get({ a: {} }) → undefined

## S11: Custom lens
- const l = lens(obj => obj.items.length, (val, obj) => ({ ...obj, count: val })); l.get({ items: [1, 2, 3] }) → 3; l.set(10, { items: [1, 2, 3] }) → { items: [1, 2, 3], count: 10 }

## S12: Original never mutated (deep)
- const obj = { a: { b: [1, 2] } }; lens.path("a.b").set([3, 4], obj); obj.a.b → [1, 2]
