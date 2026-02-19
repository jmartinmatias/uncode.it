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
