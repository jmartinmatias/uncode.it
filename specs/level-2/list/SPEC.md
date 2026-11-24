# list — Functional Linked List

## Purpose
Immutable singly-linked list with structural sharing for memory-efficient operations and predictable functional composition.

## Semantics

### Structure
```
list<T> = Nil | Cons(head: T, tail: list<T>)
```

A list is either empty (Nil) or a head element paired with a tail list.

### Core Operations

#### `nil() → list`
Create empty list.
```
nil() → []
```

#### `cons(head, tail) → list`
Prepend element to list (constant time).
```
cons(1, cons(2, nil())) → [1, 2]
```

#### `head(lst) → T`
Get first element or error if empty.
```
head([1, 2, 3]) → 1
head([]) → ERROR
```

#### `tail(lst) → list`
Get all elements except first or error if empty.
```
tail([1, 2, 3]) → [2, 3]
tail([]) → ERROR
```

#### `isEmpty(lst) → boolean`
Check if list is empty.
```
isEmpty([]) → true
isEmpty([1]) → false
```

#### `length(lst) → number`
Get number of elements.
```
length([1, 2, 3]) → 3
length([]) → 0
```

#### `append(lst1, lst2) → list`
Concatenate two lists.
```
append([1, 2], [3, 4]) → [1, 2, 3, 4]
```

#### `reverse(lst) → list`
Reverse list order.
```
reverse([1, 2, 3]) → [3, 2, 1]
```

#### `map(lst, fn) → list`
Apply function to each element.
```
map([1, 2, 3], x => x * 2) → [2, 4, 6]
```

#### `filter(lst, predicate) → list`
Keep elements matching predicate.
```
filter([1, 2, 3, 4], x => x > 2) → [3, 4]
```

#### `fold(lst, initial, fn) → T`
Reduce list to single value (left-associative).
```
fold([1, 2, 3], 0, (acc, x) => acc + x) → 6
```

#### `equals(lst1, lst2, eqFn?) → boolean`
Compare two lists for equality.
```
equals([1, 2], [1, 2]) → true
equals([1, 2], [1, 3]) → false
```

## Laws

1. **Functor Law:** `map(map(lst, f), g) === map(lst, compose(f, g))`
2. **Identity append:** `append(lst, nil()) === lst`
3. **Fold over append:** `fold(append(l1, l2), init, f) === fold(l2, fold(l1, init, f), f)`. Folding two lists appended is folding the first, then the second from where the first ended. (Corrected 24 Nov 2026. The law used to read `fold(lst, init, (a,x) => f(fold(a, init, g), x)) === fold(lst, init, (a,x) => g(a,x))` under the name "Monad associativity". It folds `a`, which is the running result and not a list, so it cannot be written down, in Lean or in any typed language.)
4. **Length preserves structure:** `length(append(l1, l2)) === length(l1) + length(l2)`

## Holdout Scenarios

1. Empty list operations
2. Single-element list
3. Map/filter chains on large lists
4. Append associativity
5. Reverse twice returns original
6. Fold with different associativities
7. Head/tail on single element
8. equals with nested lists
9. Immutability verification
10. Structural sharing verification

## Implementation Notes

Structural sharing = appending lists reuses existing tail, no copies needed.


## Rules proved (24 Nov 2026)
Proved in Lean about a model (`list_*` in `proofs/lean/Uncode/Level2.lean`): the brick's list is Lean's own list, so most of these are Lean's own facts restated under the spec's names. The code is tested against them, not proved. Two things the spec promises are facts about each language and are not in the model: that lists share memory, and that nothing can write into a list.

- **A list is empty exactly when its length is zero.** `cons` puts an element in front: it is the head, what was there is the tail, the length grows by one. A list that is not empty is its head in front of its tail.
- **Law 1:** two maps are one map with both steps; mapping with "do nothing" changes nothing. Map keeps the length; filter never lengthens and keeps only what passes.
- **Law 2, on both sides:** appending the empty list changes nothing. **Append is associative** (holdout 4). **Law 4:** lengths add. Both lists are kept whole and in order.
- **Reversing twice gives the list back** (holdout 5). The reverse of an append is the second reversed, then the first.
- **Law 3, corrected:** a fold over two lists appended is the fold of the second from where the first ended. Folding from the left is folding from the right over the reversed list (holdout 6). Length is a fold that counts.
- **Equals:** lists of different lengths are never equal. A list equals itself exactly when each of its elements does. With an exact comparison of elements, equals says yes exactly for the same list.

### The scenarios use a different style
This file gives functions: `head(lst)`, `cons(1, nil())`. SCENARIOS.md gives methods: `l.head()`, `list(1, 2, 3)`, `empty()`, `concat`, `reduce`. The content is the same. All three implementations built the functions.

### Fixed (each was reproduced before the fix)
- **TypeScript: a list could be written into.** `list.head = 99` changed it; "immutable" held only in the types. Every cell is now frozen.
- **TypeScript and Python: `take(2.5)` gave three elements**, more than asked, and `drop(2.5)` dropped three. A count is now a whole number.
- **TypeScript, Python and Go: a list holding NaN was not equal to itself** under the default comparison. It is now, following the level 0 rule for equals. A comparison the caller passes in is used as given.
- **TypeScript: two lists holding equal lists compared as different**, because the inner lists were compared by identity (holdout 8). The default comparison now compares lists inside lists as lists.
- **Python: comparing or hashing a long list with `==` or `hash` ran out of stack** at 20,000 elements, and so did `equals` on lists that hold long lists. Both are now loops.

### Still different between languages, not changed
- **`head` and `tail` of an empty list:** TypeScript throws an Error, Python raises ValueError, Go panics. Rust returns an error value.
- **Go has no `take`, `drop`, `flatMap` or `zip`**, and its `Equals` always needs a comparison (`EqualsCmp` for plain values).
- **Go keeps the length with each list**, so `Length` takes no time there and walks the list in TypeScript and Python.

Rust holds a linked list that shares its tails, with a test that the tail of a `cons` and the second half of an `append` are not copied (holdout 10). lunna gives the spec's names to its own lists.
