# 043 · iterator

Level 2 (Compounds) · family: Collections · introduced 2026-03-03

## What it is

Unified interface for iterating over any collection or sequence, enabling composable iteration patterns.

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

14 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `iterator_starts_with_everything`: A new iterator has everything left to read.
- `iterator_hasNext_agrees_with_next`: `hasNext` and `next` agree: there is a next element exactly when `hasNext` says so.
- `iterator_exhausted_gives_nothing`: Exhaustion: once `hasNext` is false, `next` gives nothing.
- `iterator_next_gives_the_first_left`: `next` gives the first element left, and what is left afterwards is the rest: in order, none skipped.
- `iterator_reset_gives_everything_again`: Reset goes back to the start, in the middle or after the end: everything is there to read again.
- `iterator_reset_twice_is_once`: Resetting twice is resetting once.
- `iterator_drained_is_exhausted`: After reading everything, nothing is left; a reset brings it all back.
- `iterator_take_gives_the_first_n`: `take n` never gives more than `n`, and gives the first ones.
- `iterator_take_and_drop_split`: Taking `n` and dropping `n` split the elements: nothing lost, nothing read twice.
- `iterator_take_after_drop`: Take after drop (law 4): skip `n`, then the next `m`.
- `iterator_law_filter_and_map_do_not_swap`: Law 1 as the spec states it is false: filtering after a map is not mapping after a filter.
- `iterator_filter_after_map`: The law that does hold: filtering after a map is mapping after a filter that tests the mapped value.
- `iterator_filter_and_map_swap_when_test_ignores_map`: So the two orders agree exactly when the test cannot tell a value from its mapped value.
- `iterator_toList_is_a_fold`: `toList` is a fold that appends each element: fold sees every element once, in order.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/iterator` |
| Python | `implementations/python/level-2/iterator` |
| Go | `implementations/go/level-2/iterator` |
| Rust | `implementations/rust/level-2/src/iterator.rs` |
| lunna | `implementations/lunna/level-2/iterator.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/iterator` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

8 rows in `BUGS.md`: 1 failed the spec as it stood, 5 were choices where the spec was silent, 0 were missing parts, 2 were wrong statements in the spec. Rows 128 to 134, 147.

## Spec

`specs/level-2/iterator/SPEC.md`, `specs/level-2/iterator/SCENARIOS.md`
