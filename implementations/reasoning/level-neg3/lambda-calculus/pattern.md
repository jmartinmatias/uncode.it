---
reviewed: 2026-03-27
---

# Lambda Calculus — Reasoning Pattern

## Pattern
Express any computation as a function that takes an input and produces an output — then build complex reasoning by combining simple functions through application and substitution.

## Structure
```
Given: [a computation to express]
Apply: [define it as a function (λ input. body); apply functions to arguments; substitute arguments into bodies]
Yield: [a reduced expression — the result of applying all functions to their arguments]
```

## When to Use
- As the universal foundation for expressing any transformation
- When you need to reason about what a function does without running it
- When you need to pass behavior (not just data) as an argument
- When building higher-order reasoning: functions that take functions as input and produce functions as output

## How It Works
1. Abstract the behavior: name the input(s) and express the transformation as a body (λx. body)
2. Apply the function to an argument: substitute the argument for the parameter throughout the body
3. Reduce (beta reduction): simplify the substituted expression step by step until no more reductions are possible
4. Curry multi-argument functions: convert `f(x, y)` into `λx. (λy. body)` — each application returns a function expecting the next argument
5. Treat the result as a value that can itself be passed, stored, or further applied
6. Stop when the expression is in normal form — no more beta reductions are possible

## Core Operations
- **Abstraction (λx. body)**: Define a function. "Given x, produce body." This is how behavior is named and deferred.
- **Application (f a)**: Apply a function f to argument a. This is how behavior is executed.
- **Beta reduction**: Replace the parameter in the body with the argument. `(λx. x + 1) 5` → `5 + 1` → `6`.
- **Alpha equivalence**: `λx. x` and `λy. y` are the same function — variable names don't matter, only structure.
- **Currying**: A function of two arguments is a function that returns a function. `λx. λy. x + y` takes x and returns a function that takes y.

## Example
Evaluating a candidate. Define: `evaluate = λcandidate. (technical_score(candidate), cultural_score(candidate), experience_score(candidate))`. This is a function that takes a candidate and produces three scores. Apply it: `evaluate(Alice)` → `(0.9, 0.7, 0.8)`. Now define: `hire = λscores. average(scores) > 0.75`. Apply: `hire(evaluate(Alice))` → `hire((0.9, 0.7, 0.8))` → `hire(0.8)` → `true`. The composition of two functions expressed the entire hiring decision. Neither function needed to know about the other — they composed through application.

## Failure Modes
- Free variable confusion: a variable used in a function body that isn't bound by the function's parameters — it picks up its value from the surrounding context, which can cause subtle errors
- Infinite reduction: some lambda expressions reduce forever (e.g., `(λx. x x)(λx. x x)`) — not all applications terminate
- Over-abstraction: wrapping everything in a lambda when a direct value is clearer
- Ignoring evaluation order: in some contexts, the order in which sub-expressions are reduced matters for termination and side effects

## Composes With
- **compose**: Function composition is beta reduction of a chain of lambdas — `(f ∘ g)(x)` = `f(g(x))`
- **curry / partial**: Currying is the lambda calculus encoding of multi-argument functions as nested single-argument functions
- **identity**: The identity function is `λx. x` — the simplest possible lambda
- **set-theory**: Set comprehension uses lambda to define membership predicates: `{x | P(x)}` = the set of x for which `(λx. P(x))` is true

## Spec Reference
Spec file: `specs/level-neg3/lambda-calculus/LAWS.md`

The spec (`LAWS.md`) defines formal lambda calculus laws verified against L0 primitives (`apply`, `compose`, `curry`, `partial`, `identity`). This pattern expresses those laws behaviorally:

| Spec Law | Pattern Expression |
|---|---|
| Alpha equivalence (`λx.x ≡ λy.y`) | Covered in Core Operations under "Alpha equivalence" |
| Beta reduction (`apply(λx.body, arg) ≡ body[x:=arg]`) | Covered in Core Operations under "Beta reduction" |
| Eta conversion (`λx.f(x) ≡ f`) | Not explicitly named in the pattern |
| Church-Rosser / confluence (reduction order doesn't change result) | Mentioned as an implicit consequence in the "Ignoring evaluation order" failure mode; not stated as a positive law |
| Curry-Howard (`curry(f)(a)(b) ≡ f(a,b)`) | Covered in Core Operations under "Currying" |
| Fixed point principle (`identity(identity) ≡ identity`) | Not covered in the pattern |
| Composition associativity (follows from beta reduction) | Covered in "Composes With" referencing `compose` |

**Gaps:**
- Eta conversion is a named law in the spec but is absent from the pattern's Core Operations and Laws.
- The fixed point (Y-combinator) principle and the identity-as-fixed-point example are missing from the pattern.
- Church-Rosser confluence is a correctness guarantee that the pattern only implies negatively (through the evaluation order failure mode) rather than stating positively.
- The spec binds each law to a specific L0 primitive; the pattern's "Composes With" section partially reflects this but lacks the law-level traceability.

## Antidote
**category-theory** — When lambda calculus focuses on the mechanics of function application, category theory steps back to ask about the structure of composition itself: what makes composition valid, when are two compositions equivalent, and what invariants must hold.
