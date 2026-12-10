# 028 · merge

Level 1 (Molecules) · family: Collections · introduced 2026-03-03

## What it is

Combine two or more values into one. Deep merge for objects, concatenation for arrays, composition for functions. The fundamental "combine" primitive.

## Interface

```
merge(a, b, ...rest) → result

Where:
  For objects: merge({a: 1}, {b: 2}) → {a: 1, b: 2}
  For arrays: merge([1, 2], [3, 4]) → [1, 2, 3, 4]
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

13 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `merge_right_wins`: Where the right record has a key, its value comes out.
- `merge_keeps_left`: Where the right record has no such key, the left one's value is kept.
- `merge_keys_are_the_union`: The result has a key exactly when one of the two has it: nothing is lost, nothing invented.
- `merge_empty`: Merging with an empty record, on either side, changes nothing.
- `merge_with_itself`: Merging a record with itself changes nothing.
- `merge_flat_associative`: For flat records the grouping does not matter: (a, b), c is a, (b, c).
- `merge_order_free_without_shared_keys`: The order matters only where both have a key: with no key in common, either order gives the same.
- `merge_lists_lengths_add`: Merging two lists is the first followed by the second: lengths add up.
- `merge_lists_empty_and_grouping`: Merging lists: an empty list changes nothing, and the grouping does not matter.
- `merge_deep_merges_nested`: Nested records are merged, not overwritten: under a shared key, the result is the flat merge of the two nested records, so the keys of both survive, and where both have a key the right one's value wins.
- `merge_deep_plain_replaces`: When the right side holds a plain value under a key, it replaces whatever the left had.
- `merge_deep_keeps_and_adds`: A key only the left has is kept; a key only the right has is added.
- `merge_deep_not_associative`: Deep merge is not associative.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/merge` |
| Python | `implementations/python/level-1/merge` |
| Go | `implementations/go/level-1/merge` |
| Rust | `implementations/rust/level-1/src/merge.rs` |
| lunna | `implementations/lunna/level-1/merge.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/merge` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

4 rows in `BUGS.md`: 0 failed the spec as it stood, 4 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 32 to 35.

## Spec

`specs/level-1/merge/SPEC.md`, `specs/level-1/merge/SCENARIOS.md`
