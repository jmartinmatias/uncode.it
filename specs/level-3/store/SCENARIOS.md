# SCENARIOS: store
# ⚠️ HOLDOUT

## S1: Get initial state
- const s = store({ count: 0, name: "test" }); s.get() → { count: 0, name: "test" }

## S2: Set replaces state
- s.set({ count: 5, name: "updated" }); s.get().count → 5

## S3: Update with function
- const s = store({ count: 0 }); s.update(state => ({ ...state, count: state.count + 1 })); s.get().count → 1

## S4: Subscribe notified
- const s = store({ x: 0 }); let notified = false; s.subscribe(() => notified = true); s.update(s => ({ x: 1 })); notified → true

## S5: Update with lens
- const s = store({ user: { name: "JL", age: 40 } }); const age = lens(st => st.user.age, (st, a) => ({ ...st, user: { ...st.user, age: a } })); s.update(age, a => a + 1); s.get().user.age → 41
- (S5 and S6 rewritten 30 Nov 2026: `lens.path("user.age")` exists only in Go; every language builds a lens from a getter and a setter.)

## S6: Get with lens
- s.get(lens(st => st.user.name, (st, n) => ({ ...st, user: { ...st.user, name: n } }))) → "JL"

## S7: Select — deduped
- const s = store({ a: 1, b: 2 }); let calls = 0; s.select(state => state.a).subscribe(() => calls++); s.update(state => ({ ...state, b: 99 })); calls → 0 (a didn't change)

## S8: Transaction — single notification
- const s = store({ x: 0 }); let notifications = 0; s.subscribe(() => notifications++); s.transaction(() => { s.update(state => ({ x: 1 })); s.update(state => ({ x: 2 })); s.update(state => ({ x: 3 })); return s.get() }); notifications → 1
- (Rewritten 30 Nov 2026: the updates are made on the store itself. The callback's argument is the state in TypeScript and Python and a pointer to it in Go, not a store, so `update` could not be called on it. In TypeScript the state after the transaction is what the callback returns, hence `return s.get()`.)

## S9: Undo
- const s = store({ x: 0 }); s.update(state => ({ x: 1 })); s.update(state => ({ x: 2 })); s.undo(); s.get().x → 1

## S10: Redo
- s.redo(); s.get().x → 2

## S11: Computed
- const s = store({ items: [1, 2, 3] }); const total = s.computed("total", state => state.items.reduce((a, b) => a + b, 0)); total → 6

## S12: Immutable — old state preserved
- const s = store({ x: 0 }); const old = s.get(); s.update(state => ({ x: 1 })); old.x → 0
