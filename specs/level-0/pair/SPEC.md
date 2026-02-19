# SPEC: pair

## Purpose
The simplest possible container. Two values, together. Everything more complex (lists, maps, trees) can be built from pairs. This is the atom of data structures.

## Interface (pseudocode)
```
pair(first, second) → Pair
first(pair) → the first value
second(pair) → the second value
mapPair(fn1, fn2, pair) → pair(fn1(first), fn2(second))
```

## Behavior
- first(pair(a, b)) = a
- second(pair(a, b)) = b
- pair is immutable: cannot change first or second after creation
- mapPair applies fn1 to first and fn2 to second, returns new pair
- mapPair(identity, identity, p) = p (values equal, new pair)
- Works with any types: pair(1, "hello"), pair(fn, [1,2,3])
- Pairs of pairs = trees: pair(pair(1,2), pair(3,4))

## Why It Exists
- Linked list: pair(head, tail) where tail is another pair or nothing
- Key-value: pair(key, value)
- Function return of two values without language-specific tuples
- Church encoding foundation: everything can be built from pairs + nothing
