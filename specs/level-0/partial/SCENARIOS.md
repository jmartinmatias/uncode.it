# SCENARIOS: partial
# ⚠️ HOLDOUT

## S1: Fix first arg
- add = (a, b) → a + b
- partial(add, 5)(3) → 8

## S2: Fix multiple args
- fn = (a, b, c) → a + b + c
- partial(fn, 1, 2)(3) → 6

## S3: Fix all args
- partial(add, 5, 3) → 8 (immediate result)

## S4: Fix no args
- partial(add) behaves same as add

## S5: curry basic
- curry(add)(5)(3) → 8

## S6: curry multi-arg call
- curry(add)(5, 3) → 8 (both at once also works)

## S7: curry preserves arity
- curried = curry((a, b, c) → a + b + c)
- curried(1)(2)(3) → 6
- curried(1, 2)(3) → 6
- curried(1)(2, 3) → 6

## S8: Compose with partial
- compose(partial(add, 10), partial(multiply, 2))(5) → 30 ((5+10)*2)

## S9: Partial creates predicates
- isZero = partial(equals, 0)
- isZero(0) → true
- isZero(5) → false

## S10: No mutation of original function
- add still works as (a,b) → a+b after partial(add, 5) is created

## S11: Partial of partial
- add5 = partial(add, 5)
- result = add5(3) → 8
- This is equivalent to partial(partial(add, 5), 3) → 8
