# SCENARIOS: compose
# ⚠️ HOLDOUT

## S1: Basic left-to-right
- compose(x → x + 1, x → x * 2)(5) → 12 (5+1=6, 6*2=12)

## S2: Basic right-to-left
- composeRight(x → x + 1, x → x * 2)(5) → 11 (5*2=10, 10+1=11)

## S3: Type transformation
- compose(n → n.toString(), s → s.length)(42) → 2

## S4: Left identity
- compose(identity, f)(x) ≡ f(x) for any f, x

## S5: Right identity
- compose(f, identity)(x) ≡ f(x) for any f, x

## S6: Associativity
- compose(compose(f, g), h)(x) ≡ compose(f, compose(g, h))(x)

## S7: composeAll — multiple functions
- composeAll(x → x + 1, x → x * 2, x → x - 3)(5) → 9 (5+1=6, 6*2=12, 12-3=9)

## S8: composeAll — empty
- composeAll()(42) → 42 (identity)

## S9: composeAll — single function
- composeAll(x → x + 1)(5) → 6

## S10: Lazy — does not execute eagerly
- fn = compose(sideEffect1, sideEffect2)
- Neither side effect runs until fn is called

## S11: Error propagation
- If f throws, g is never called, error propagates

## S12: Composing compose itself
- doubleCompose = compose(compose(f, g), compose(h, j))
- Must work correctly (functions are values)
