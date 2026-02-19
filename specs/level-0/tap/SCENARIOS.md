# SCENARIOS: tap
# ⚠️ HOLDOUT

## S1: Returns original value
- tap(x → console.log(x))(42) → 42

## S2: Side effect executes
- log = []; tap(x → log.push(x))(42)
- log now contains [42]
- return value is still 42

## S3: Ignores fn return value
- tap(x → x * 100)(42) → 42 (not 4200)

## S4: In a pipe
- log = []
- pipe(x → x+1, tap(x → log.push(x)), x → x*2)(5)
- result: 12 (5+1=6, *2=12)
- log contains [6] (tapped after +1, before *2)

## S5: Multiple taps
- log1 = []; log2 = []
- pipe(tap(x → log1.push(x)), x → x+1, tap(x → log2.push(x)))(5)
- log1 = [5], log2 = [6]

## S6: tap(identity) is no-op
- tap(identity)(42) → 42

## S7: Error propagation
- tap(() → { throw "boom" })(42) → throws "boom"

## S8: Does not mutate value
- obj = {a: 1}
- tap(x → x.b = 2)(obj) → obj
- Note: tap CAN mutate (it's the side-effect window), but the RETURN is unchanged
