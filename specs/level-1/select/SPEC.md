# SPEC: select

## Purpose
Pattern matching primitive. Maps an input to one of N branches based on matching conditions. The functional equivalent of switch/case but composable and type-safe.

## Interface (pseudocode)
```
select(cases, defaultCase?) → function(input) → result

Where:
  cases:        list of { when: input → boolean, then: input → result }
  defaultCase:  input → result  (optional)
```

## Behavior
- Evaluates cases in order
- Returns result of FIRST matching case's `then` branch
- If no case matches and `defaultCase` provided: returns `defaultCase(input)`
- If no case matches and no default: returns nothing/nil/undefined
- Short-circuits: stops evaluating after first match
- Must be pure: no side effects, no mutation
- Must be generic and composable (returns a function)
- Async variant: `selectAsync`

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **The first case that matches decides.** If nothing before a case matches and it does, its `then` gives the result.
- **Once a case has matched, nothing after it matters**: no later test is looked at, no later `then` runs, and the default is not consulted. Tests are looked at one by one, in order, each at most once.
- **If no case matches, the default decides; with no default there is no result.** With a default there is always a result.
- **Two lists of cases, one after the other**: the first decides if it can, otherwise the second.
- **A case whose test always passes catches everything after it**, so a default behind it is never reached.
- **One case and a default is if-then-else.**
- **Whatever a test or a `then` returns is waited for** in the async variant before it is judged: a plain function that returns a promise or coroutine is run to its end.
- A result that is itself "nothing" cannot be told apart from "no case matched". In Go's typed form, "no result" is the zero value.
