# SPEC: list

## Purpose
Immutable linked list built from pairs and nothing. The fundamental recursive data structure — head + tail, terminated by nothing.

## Composed From (Level 0-1)
- `pair` (Level 0) — cons cell (head, tail)
- `nothing` (Level 0) — empty list terminator
- `loop` (Level 1) — traversal
- `map`, `filter`, `reduce` (Level 1) — collection operations

## Interface (pseudocode)
```
cons(head, tail) → List<A>    (prepend element)
empty()          → List<A>    (empty list = nothing)
list(a, b, c)    → List<A>    (convenience constructor)

list.head()       → A              (first element, throws if empty)
list.tail()       → List<A>        (rest of list, throws if empty)
list.isEmpty()    → boolean
list.length()     → number
list.map(fn)      → List<B>
list.filter(pred) → List<A>
list.reduce(fn, init) → B
list.concat(other)    → List<A>    (append another list)
list.reverse()        → List<A>
list.toArray()        → A[]        (convert to native array)
fromArray(arr)        → List<A>    (convert from native array)
```

## Behavior
- Immutable — cons returns a new list, original unchanged
- Structural sharing — cons(x, existingList) reuses existingList
- head/tail on empty list throws (use isEmpty to check first)
- map preserves length and order
- filter preserves order, may reduce length
- reduce processes left-to-right (head first)
- Recursive structure: every list is either empty or cons(head, tail)
- Composable: list operations return lists, chainable
