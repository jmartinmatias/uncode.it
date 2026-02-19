# SPEC: is-type

## Purpose
Type inspection. Determine what kind of value something is. The primitive that enables runtime dispatch and validation.

## Interface (pseudocode)
```
isType(value) → string                    // returns type name
isNumber(value) → boolean
isString(value) → boolean  
isBool(value) → boolean
isFunction(value) → boolean
isList(value) → boolean
isPair(value) → boolean
isNothingType(value) → boolean            // alias for isNothing, but in the type family
```

## Behavior
- isType returns a string identifier: "number", "string", "boolean", "function", "pair", "list", "nothing", "object"
- Each is-predicate is a specialization: isNumber(x) ≡ equals(isType(x), "number")
- isType(nothing) → "nothing"
- isType(pair(1,2)) → "pair"
- isType(42) → "number"
- isType("hi") → "string"
- isType(true) → "boolean"
- isType(x → x) → "function"
- All is-predicates are composable: can be used in guard, select, filterBy
- Language-idiomatic mapping: in Rust these map to match, in Python to isinstance, etc.

## Why It Exists
- Runtime dispatch: select([{when: isNumber, then: ...}, {when: isString, then: ...}])
- Validation: guard([{check: isFunction, message: "Expected a function"}])
- The bridge between dynamic and typed worlds
