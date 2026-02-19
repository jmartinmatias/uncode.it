# SCENARIOS: is-type
# ⚠️ HOLDOUT

## S1: Number
- isType(42) → "number"
- isNumber(42) → true
- isNumber("42") → false

## S2: String
- isType("hello") → "string"
- isString("hello") → true
- isString(42) → false

## S3: Boolean
- isType(true) → "boolean"
- isBool(false) → true
- isBool(0) → false

## S4: Function
- isType(x → x) → "function"
- isFunction(identity) → true
- isFunction(42) → false

## S5: Nothing
- isType(nothing) → "nothing"
- isNothingType(nothing) → true

## S6: Pair
- isType(pair(1,2)) → "pair"
- isPair(pair(1,2)) → true
- isPair([1,2]) → false

## S7: Composable as predicates
- guard([{check: isNumber, message: "must be number"}])(42) → {ok: true}
- guard([{check: isNumber, message: "must be number"}])("hi") → {ok: false}

## S8: In select
- select([{when: isNumber, then: x → x*2}, {when: isString, then: s → s.length}])
- input 5 → 10
- input "hello" → 5

## S9: Edge — empty string
- isString("") → true (empty string is still a string)

## S10: Edge — zero
- isNumber(0) → true (zero is still a number)
