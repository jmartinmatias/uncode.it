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
3. **Monad associativity:** `fold(lst, init, (a,x) => f(fold(a, init, g), x)) === fold(lst, init, (a,x) => g(a,x))`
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
