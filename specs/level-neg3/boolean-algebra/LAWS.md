# LAWS: Boolean Algebra

Verified against Level 0: `not`, `and`, `or`

## Identity
- and(a, true) ≡ a
- or(a, false) ≡ a

## Annihilation
- and(a, false) ≡ false
- or(a, true) ≡ true

## Idempotence
- and(a, a) ≡ a
- or(a, a) ≡ a

## Complement
- and(a, not(a)) ≡ false
- or(a, not(a)) ≡ true

## Double Negation
- not(not(a)) ≡ a

## Commutativity
- and(a, b) ≡ and(b, a)
- or(a, b) ≡ or(b, a)

## Associativity
- and(a, and(b, c)) ≡ and(and(a, b), c)
- or(a, or(b, c)) ≡ or(or(a, b), c)

## Distributivity
- and(a, or(b, c)) ≡ or(and(a, b), and(a, c))
- or(a, and(b, c)) ≡ and(or(a, b), or(a, c))

## De Morgan's Laws
- not(and(a, b)) ≡ or(not(a), not(b))
- not(or(a, b)) ≡ and(not(a), not(b))

## Absorption
- and(a, or(a, b)) ≡ a
- or(a, and(a, b)) ≡ a
