# LAWS: Lambda Calculus

Verified against Level 0: `apply`, `compose`, `curry`, `partial`, `identity`

## Alpha Equivalence (renaming)
- λx.x ≡ λy.y                               (variable names don't matter)
- In code: identity ≡ (x => x) ≡ (y => y)

## Beta Reduction (application)
- apply(λx.body, arg) ≡ body[x := arg]       (function application)
- apply(x => x + 1, 5) ≡ 6

## Eta Conversion (simplification)
- λx.f(x) ≡ f                               (wrapping is redundant)
- (x => identity(x)) ≡ identity

## Church-Rosser (confluence)
- Order of reduction doesn't change the result
- apply(compose(f, g), x) ≡ g(f(x)) regardless of evaluation strategy

## Curry-Howard Correspondence
- curry(f)(a)(b) ≡ f(a, b)                  (currying preserves semantics)
- partial(f, a)(b) ≡ f(a, b)                (partial application preserves semantics)

## Fixed Point
- identity IS its own fixed point: identity(identity) ≡ identity
- every constant function has a fixed point: constant(c)(c) ≡ c
- Not every function has a fixed point: not(x) ≡ x has no solution. The Y-combinator gives
  fixed points of untyped lambda terms, which is how recursion is defined, not a fixed value
  for every function. Corrected 22 Nov 2026; proved in proofs/lean/Uncode/LevelNeg3.lean
  (not_every_function_has_a_fixed_point, constant_has_a_fixed_point).

## Composition is Associative
- compose(f, compose(g, h)) ≡ compose(compose(f, g), h)
- Follows from beta reduction: both reduce to λx.h(g(f(x)))
