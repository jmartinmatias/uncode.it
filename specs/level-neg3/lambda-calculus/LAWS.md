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

## Fixed Point (Y-combinator principle)
- For recursive definitions: there exists a fixed point where f(x) = x
- identity IS its own fixed point: identity(identity) ≡ identity

## Composition is Associative
- compose(f, compose(g, h)) ≡ compose(compose(f, g), h)
- Follows from beta reduction: both reduce to λx.h(g(f(x)))
