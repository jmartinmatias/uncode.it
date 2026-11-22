# LAWS: Category Theory

Verified against Level 0: `identity`, `compose`
Verified against Level 1: `map`, `pipe`

## Identity Laws (Morphisms)
- compose(identity, f) ≡ f                  (left identity)
- compose(f, identity) ≡ f                  (right identity)

## Associativity
- compose(f, compose(g, h)) ≡ compose(compose(f, g), h)

## Functor Laws (map)
- map(identity) ≡ identity                  (preserves identity)
- map(compose(f, g)) ≡ compose(map(f), map(g))  (preserves composition)

## Pipe ≡ Compose (both left to right)
- pipe(f, g)(x) ≡ compose(f, g)(x) ≡ g(f(x))  (level 0's compose already runs left to right)
- pipe(f, g) ≡ g ∘ f                          (the reverse of mathematical composition, ∘)
- Corrected 22 Nov 2026: the earlier law "pipe(f, g)(x) ≡ compose(g, f)(x)" is false with
  level 0's compose (f = +1, g = ×2, x = 1 gives 4 and 3). Proved in proofs/lean/Uncode/LevelNeg3.lean
  (pipe_is_not_reversed_compose, pipe_is_compose).

## Endofunctor (map on same category)
- map(f): Collection<A> → Collection<B>     (stays in same category)
- map preserves structure (length, order)
