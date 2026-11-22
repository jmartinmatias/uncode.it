# SCENARIOS: compare
# ⚠️ HOLDOUT

## S1: Less than
- compare(1, 2) → -1

## S2: Greater than
- compare(5, 3) → 1

## S3: Equal
- compare(4, 4) → 0

## S4: Strings lexicographic
- compare("apple", "banana") → -1
- compare("banana", "apple") → 1
- compare("same", "same") → 0

## S5: Consistency
- if compare(a, b) = -1 then compare(b, a) = 1

## S6: compareBy
- compareBy(x → x.age)({age: 25}, {age: 30}) → -1
- compareBy(x → x.age)({age: 30}, {age: 25}) → 1

## S7: compareBy with strings
- compareBy(x → x.name)({name: "Alice"}, {name: "Bob"}) → -1

## S8: reverseCompare
- rev = reverseCompare(compare)
- rev(1, 2) → 1 (flipped from -1)
- rev(5, 3) → -1 (flipped from 1)

## S9: Composable — usable as sort comparator
- sort([3, 1, 2], compare) → [1, 2, 3]
- sort([3, 1, 2], reverseCompare(compare)) → [3, 2, 1]

## S10: compareBy composable
- sort(people, compareBy(p → p.age)) → sorted by age ascending

## S11: NaN goes last
- compare(NaN, 1) → 1
- compare(1, NaN) → -1
- compare(NaN, +infinity) → 1
- compare(NaN, NaN) → 0

## S12: Sorting with NaN
- sort([3, NaN, 1, 2], compare) → [1, 2, 3, NaN]
- sort([NaN, 2, NaN, 1], compare) → [1, 2, NaN, NaN]
- sort([3, NaN, 1], reverseCompare(compare)) → [NaN, 3, 1]

## S13: Strings by code point
- compare("｡", "😀") → -1 (U+FF61 before U+1F600)
- compare("😀", "｡") → 1
- compare("a😀", "a😀b") → -1 (a prefix comes first)
- compare("😀", "😀") → 0
- sort(["😀", "｡", "a"], compare) → ["a", "｡", "😀"]
