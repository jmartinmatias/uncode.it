# Compose — Scenarios

Behavioral scenarios that any implementation of compose must satisfy.

---

## S1: Basic two-function composition
Given: f(x) = x + 1, g(x) = x * 2
Expected: `compose(f, g)(3)` = f(g(3)) = f(6) = 7
Must NOT: apply in wrong order (g after f = 7, but f first then g = 8 — wrong)

## S2: Associativity
Given: f, g, h
Expected: `compose(f, compose(g, h))` ≡ `compose(compose(f, g), h)` for all inputs
Must NOT: grouping of compose operations change the result

## S3: Identity as neutral element
Given: any f
Expected: `compose(f, identity)` ≡ f and `compose(identity, f)` ≡ f
Must NOT: composing with identity change f's behavior

## S4: Type flow
Given: f: A → B, g: B → C
Expected: `compose(f, g)` produces C from A
Must NOT: compose allow incompatible function chains (B must match between f output and g input)

## S5: N-ary composition
Given: a chain of 5+ functions [f1, f2, f3, f4, f5]
Expected: `compose(f1, f2, f3, f4, f5)(x)` ≡ f1(f2(f3(f4(f5(x)))))
Must NOT: order reverse or output differ from left-to-right application

## S6: Composition with throwing function
Given: f throws on certain inputs, g wraps f
Expected: compose faithfully propagates the throw — it does not swallow errors
Must NOT: compose catch or transform errors from composed functions
