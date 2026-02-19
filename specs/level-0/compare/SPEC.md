# SPEC: compare

## Purpose
Ordering comparison. Determines the relative order of two values.

## Interface (pseudocode)
```
compare(a, b) → -1 | 0 | 1                   // a < b → -1, a = b → 0, a > b → 1
compareBy(fn) → comparator                     // compare by derived value: compareBy(x → x.age)
reverseCompare(comparator) → comparator        // flip ordering
```

## Behavior
- compare returns: -1 if a < b, 0 if a equals b, 1 if a > b
- Default ordering: numeric for numbers, lexicographic for strings
- compareBy(fn)(a, b) ≡ compare(fn(a), fn(b))
- reverseCompare(cmp)(a, b) ≡ cmp(b, a)
- Must be consistent: if compare(a,b) = -1 then compare(b,a) = 1
- Must be transitive: if a < b and b < c then a < c

## Why It Exists
- Sorting: sort(list, compare) or sort(list, compareBy(x → x.name))
- Min/max: select the smallest/largest using compare
- Range checks: combine with and for between(lo, hi)
- Building block for ordered data structures
