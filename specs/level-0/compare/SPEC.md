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
- Strings compare by Unicode code point, character by character; a string that is a prefix of another comes first. This is Python's and Go's order (and UTF-8 byte order). JavaScript's own < compares UTF-16 code units and must not be used: it puts "😀" (U+1F600) before "｡" (U+FF61). Chosen 22 Nov 2026; see specs/level-neg1/SUBSTRATE.md, "Text"
- compareBy(fn)(a, b) ≡ compare(fn(a), fn(b))
- reverseCompare(cmp)(a, b) ≡ cmp(b, a)
- Must be consistent: if compare(a,b) = -1 then compare(b,a) = 1
- Must be transitive: if a < b and b < c then a < c
- NaN goes after every number, including +infinity: compare(NaN, x) → 1 and compare(x, NaN) → -1 for any number x
- compare(NaN, NaN) → 0, in agreement with equals (NaN equals NaN)
- Why NaN needs its own rule: under the language's own < and ==, NaN is neither less, equal nor greater, so the literal reading answers 1 both ways round, which breaks consistency and sorting. Putting it last (not first) keeps real numbers at the front of a sorted list. Both orders are proved sound in proofs/lean (nanLast_*, nanFirst_*); this spec chooses last (owner, 22 Nov 2026)

## Why It Exists
- Sorting: sort(list, compare) or sort(list, compareBy(x → x.name))
- Min/max: select the smallest/largest using compare
- Range checks: combine with and for between(lo, hi)
- Building block for ordered data structures
