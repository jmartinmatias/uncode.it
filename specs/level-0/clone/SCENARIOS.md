# SCENARIOS: clone
# ⚠️ HOLDOUT

## S1: Object — new reference
- const a = { x: 1 }; const b = clone(a); b === a → false; b.x → 1

## S2: Deep clone — nested objects independent
- const a = { x: { y: 1 } }; const b = clone(a); b.x.y = 99; a.x.y → 1

## S3: Array
- const a = [1, [2, 3]]; const b = clone(a); b[1].push(4); a[1] → [2, 3]

## S4: Primitives pass through
- clone(42) → 42; clone("hello") → "hello"; clone(true) → true; clone(null) → null; clone(undefined) → undefined

## S5: Date
- const d = new Date("2026-02-20"); const c = clone(d); c.setFullYear(2000); d.getFullYear() → 2026

## S6: RegExp
- const r = /test/gi; const c = clone(r); c.source → "test"; c.flags includes "g" and "i"; c !== r

## S7: Circular reference — no infinite loop
- const a = { x: 1 }; a.self = a; const b = clone(a); b.self === b → true; b.self !== a → true

## S8: Mutation of clone doesn't affect original
- const a = { items: [1, 2], nested: { deep: true } }; const b = clone(a); b.items.push(3); b.nested.deep = false; a.items → [1, 2]; a.nested.deep → true

## S9: Functions returned as-is
- const fn = x => x * 2; clone(fn) === fn → true

## S10: Empty structures
- clone({}) → {}; clone([]) → []

## S11: Map and Set
- const m = new Map([["a", { x: 1 }]]); const c = clone(m); c.get("a").x = 99; m.get("a").x → 1

## S12: Symbol keys preserved
- const s = Symbol("key"); const a = { [s]: "value" }; const b = clone(a); b[s] → "value"
