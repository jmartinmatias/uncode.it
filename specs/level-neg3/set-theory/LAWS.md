# LAWS: Set Theory

Verified against Level 1: `filter`, `map`, `reduce`, `merge`

## Filter as Set Operations

### Intersection
- filter(A, and(p, q)) ≡ filter(filter(A, p), q)

### Union (via merge)
- merge(filter(A, p), filter(A, q)) ⊇ filter(A, or(p, q))

### Complement
- filter(A, not(p)) ≡ A \ filter(A, p)

### Identity
- filter(A, () => true) ≡ A                 (universal set)
- filter(A, () => false) ≡ ∅                 (empty set)

### Idempotence
- filter(filter(A, p), p) ≡ filter(A, p)    (filtering twice = filtering once)

## Map as Function Application over Sets

### Cardinality Preservation
- |map(f, A)| = |A|                          (map preserves size)

### Identity
- map(identity, A) ≡ A                      (identity map = no change)

### Composition
- map(compose(f, g), A) ≡ map(g, map(f, A)) (map distributes over compose)

## Reduce as Fold

### Empty Set
- reduce(f, init, ∅) ≡ init                 (fold of empty = initial)

### Singleton
- reduce(f, init, {x}) ≡ f(init, x)         (fold of one = one application)

## Merge as Union

### Commutativity (arrays)
- |merge(A, B)| = |A| + |B|                 (concatenation preserves total)

### Identity
- merge(A, ∅) ≡ A                           (merge with empty = identity)
- merge(∅, A) ≡ A
