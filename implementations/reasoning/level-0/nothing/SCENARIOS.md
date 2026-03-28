# Nothing — Scenarios

Behavioral scenarios that any implementation of nothing must satisfy.

---

## S1: nothing represents the absence of a value
nothing is the canonical signal that no value is present; it is not a value itself.

## S2: nothing is distinct from null, undefined, 0, false, and empty string
nothing must not be conflated with any falsy primitive; it is a dedicated absence type.

## S3: nothing has no extractable value
Attempting to extract a value from nothing yields no result; there is nothing to retrieve.

## S4: nothing is a singleton — all references to nothing are equivalent
There is only one nothing; any two references to nothing compare as equal under the relevant equality relation.

## S5: Operations on nothing return nothing (if nothing is used as a monad/option)
When nothing participates in map, flatMap, or similar operations, the result is nothing without invoking the supplied function.
