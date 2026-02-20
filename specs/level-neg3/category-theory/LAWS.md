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

## Pipe ≡ Reversed Compose
- pipe(f, g)(x) ≡ compose(g, f)(x)          (pipe is left-to-right compose)

## Endofunctor (map on same category)
- map(f): Collection<A> → Collection<B>     (stays in same category)
- map preserves structure (length, order)
