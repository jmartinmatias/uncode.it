# SCENARIOS: noop
# ⚠️ HOLDOUT

## S1: Returns undefined
- noop() → undefined

## S2: Accepts arguments, returns undefined
- noop(1, 2, 3) → undefined

## S3: Accepts any type
- noop("hello", { a: 1 }, [1, 2], null) → undefined

## S4: No side effects
- let x = 0; noop(x++); x → 1 (argument evaluated, but noop itself has no effects)

## S5: Usable as callback
- [1, 2, 3].forEach(noop) → no error, no effect

## S6: Composable — identity absorbs noop
- pipe(noop, identity)(42) → undefined (noop kills the value)

## S7: tap(noop) is identity
- tap(noop)(42) → 42 (noop runs, value passes through)

## S8: Is a function
- typeof noop → "function"
