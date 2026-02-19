# SPEC: if-then

## Purpose
A composable conditional execution primitive. Takes a predicate and two branches (then/else). Returns the result of the executed branch.

## Interface (pseudocode)
```
ifThen(predicate, thenBranch, elseBranch?) → function(input) → result

Where:
  predicate:    input → boolean
  thenBranch:   input → result
  elseBranch:   input → result  (optional)
```

## Behavior
- Evaluates `predicate(input)`
- If true: returns `thenBranch(input)`
- If false and `elseBranch` provided: returns `elseBranch(input)`
- If false and no `elseBranch`: returns nothing/nil/undefined
- Must be pure: no side effects, no mutation of input
- Must be generic: works with any input and output types
- Must be composable: returns a function, output can feed into another ifThen or pipe
- Async variant: `ifThenAsync` — handles async predicates and branches

## Constraints
- Zero dependencies
- Single module/file
- No classes — pure functions only
- Idiomatic to the target language
