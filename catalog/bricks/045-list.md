# 045 · list

Level 2 (Compounds) · family: Collections · introduced 2026-03-03

## What it is

Immutable singly-linked list with structural sharing for memory-efficient operations and predictable functional composition.

## Interface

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

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

17 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `list_empty_iff_length_zero`: A list is empty exactly when its length is zero.
- `list_cons_head_tail_length`: Putting an element in front: it is the head, what was there is the tail, and the length grows by one.
- `list_is_head_then_tail`: A list that is not empty is its head in front of its tail.
- `list_map_laws`: Law 1: two maps in a row are one map with both steps; mapping with "do nothing" changes nothing.
- `list_map_and_filter_sizes`: Map keeps the length; filter never makes a list longer and keeps only what passes.
- `list_append_empty`: Law 2, on both sides: appending the empty list changes nothing.
- `list_append_is_associative`: Appending is associative: three lists in a row give the same list however they are grouped.
- `list_append_adds_lengths`: Law 4: the length of two lists appended is the sum of their lengths.
- `list_append_keeps_both`: Appending keeps both lists whole and in order: the first is the start, the second the end.
- `list_reverse_twice`: Reversing twice gives the list back; reversing keeps the length.
- `list_reverse_of_append`: Reversing two lists appended is the second reversed, then the first reversed.
- `list_fold_of_append`: What law 3 should say: folding two lists appended is folding the first, then the second from where the first ended.
- `list_fold_left_is_fold_right_reversed`: Folding from the left is folding from the right over the reversed list.
- `list_length_is_a_fold`: Length is a fold that counts.
- `list_equals_needs_same_length`: Lists of different lengths are never equal.
- `list_equals_itself_iff_elements_do`: If every element equals itself, every list equals itself.
- `list_equals_is_sameness`: With an exact comparison of elements, `equals` says yes exactly for the same list.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/list` |
| Python | `implementations/python/level-2/list` |
| Go | `implementations/go/level-2/list` |
| Rust | `implementations/rust/level-2/src/list.rs` |
| lunna | `implementations/lunna/level-2/list.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/list` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

7 rows in `BUGS.md`: 1 failed the spec as it stood, 4 were choices where the spec was silent, 1 were missing parts, 1 were wrong statements in the spec. Rows 135 to 140, 674.

## Spec

`specs/level-2/list/SPEC.md`, `specs/level-2/list/SCENARIOS.md`
