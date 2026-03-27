# Matcher — Scenarios

Behavioral scenarios that any implementation of matcher must satisfy.

---

## S1: match(value, patterns) returns result of first matching pattern
The matcher tests the value against patterns in order and returns the result associated with the first match.

## S2: No pattern matches → default case or failure
When no pattern matches, a declared default/wildcard handler is used; if none is provided, a failure is signaled.

## S3: Patterns evaluated in declaration order — first match wins
Pattern testing proceeds top-to-bottom; once a match is found, subsequent patterns are not tested.

## S4: Matched value is available in the pattern's handler
The handler function for a matched pattern receives the matched value (or relevant extracted data) as its argument.

## S5: matcher is exhaustive — document whether all cases must be covered at definition time
Implementations must state whether exhaustiveness is enforced at construction time, at call time, or not at all.
