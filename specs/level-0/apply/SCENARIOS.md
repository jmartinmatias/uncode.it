# SCENARIOS: apply
# ⚠️ HOLDOUT

## S1: Basic application
- apply(x → x + 1, 5) → 6

## S2: Apply with identity
- apply(identity, 42) → 42

## S3: Apply with constant
- apply(constant("hello"), 999) → "hello"

## S4: applyTo — value first
- applyTo(5)(x → x * 2) → 10

## S5: applyTo — many functions, one value
- [x→x+1, x→x*2, x→x*x].map(applyTo(3)) → [4, 6, 9]

## S6: applyAll — spread
- applyAll((a,b,c) → a+b+c, [1,2,3]) → 6

## S7: applyLater — deferred
- thunk = applyLater(x → x + 1, 5)
- thunk is a function, not 6 yet
- thunk() → 6

## S8: No mutation
- fn and value unchanged after apply

## S9: Compose expressed as apply
- apply(g, apply(f, x)) ≡ compose(f, g)(x)

## S10: applyTo composable
- pipe(applyTo(5))(fn) works in a pipeline
