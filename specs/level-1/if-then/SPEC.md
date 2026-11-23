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

## Rules proved in Lean and checked in every language (23 Nov 2026)
- **When the test passes the then-branch decides; when it fails the else-branch does.** The branch not taken is not run and does not affect the result.
- **The same thing on both branches makes the test irrelevant. Turning the test round swaps the branches.**
- **Asking the same question again inside a branch adds nothing.**
- **Without an else: a result when the test passes, nothing when it fails.** Filling in the missing else gives the full form.
- **if-then is a select of one case**, and a chain of if, else-if, else is a select of two cases with a default.
- **The test is run exactly once, and exactly one branch at most.**
- **Whatever the test or a branch returns is waited for** in the async variant before it is judged: a plain function that returns a promise or coroutine is run to its end.
- "Passes" is the language's own idea of true. Go's form also says whether there was a result, so "no result" is never mistaken for a zero.
