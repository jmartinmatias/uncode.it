# 029 · pipe

Level 1 (Molecules) · family: Control flow · introduced 2026-03-03

## What it is

Function composition primitive. Chains functions left-to-right so the output of each becomes the input of the next. The backbone of data flow.

## Interface

```
pipe(fn1, fn2, ..., fnN) → function(input) → result

Where:
  fn1: A → B
  fn2: B → C
  ...
  fnN: Y → Z
  result: pipe(fn1..fnN)(input: A) → Z
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

36 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `map_keeps_length`: map keeps the number of elements.
- `map_keeps_positions`: map keeps the order: what is at position `i` afterwards is `f` of what was there before.
- `map_identity`: Mapping the identity changes nothing.
- `map_then_map`: Two maps in a row are one map of the two functions chained.
- `map_over_parts`: map works piece by piece: a collection in two parts can be mapped part by part.
- `mapIdx_keeps_length`: The variant that also hands the position to the function keeps the number of elements too.
- `filter_keeps_order`: filter invents nothing and keeps the order: its result is the collection with elements left out.
- `filter_kept_pass`: Everything filter keeps passes the test...
- `filter_keeps_all_that_pass`: ...and everything that passes the test is kept.
- `filter_not_longer`: filter never makes a collection longer.
- `filter_twice`: Filtering twice with the same test is filtering once.
- `filter_then_filter`: Two filters in a row are one filter that asks for both.
- `filter_all_or_none`: A test everything passes keeps everything; a test nothing passes keeps nothing.
- `filter_after_map`: Filtering after a map is mapping after filtering on the mapped test.
- `reduce_empty_no_start`: An empty collection and no start value: there is no answer (the implementations refuse).
- `reduce_single_no_start`: One element and no start value: that element, and the reducer is not consulted.
- `reduce_no_start_is_first_as_start`: No start value is the same as using the first element as the start value.
- `reduce_empty_with_start`: An empty collection with a start value gives the start value back.
- `reduce_over_parts`: reduce works piece by piece: reduce the first part, then go on from there with the second.
- `count_is_a_reduce`: Counting is a reduce.
- `map_is_a_reduce`: map is a reduce: collect `f` of each element, in order.
- `filter_is_a_reduce`: filter is a reduce: collect the elements that pass, in order.
- `pipe_empty_and_single`: An empty pipe changes nothing; a pipe of one step is that step.
- `pipe_first_step_first`: The steps run left to right: the first one first.
- `pipe_joins`: Pipes join end to end: one long pipe is the first part, then the second.
- `pipe_stops_at_a_failure`: When a step fails, its error comes out and the steps after it do not run: the answer no longer depends on them.
- `pipeE_joins`: A failing pipe joined to more steps fails the same way; a succeeding one hands its value on.
- `pipeE_without_failures`: When no step fails, the failing kind of pipe gives what the plain pipe gives.
- `pipe_is_composeAll`: Built from level 0: a pipe is level 0's `composeAll` over its steps.
- `pipe_of_two_is_compose`: Built from level 0: a pipe of two steps is `compose`.
- `map_identity_and_compose`: Built from level 0: mapping with `identity` changes nothing, and two maps are one map of `compose`.
- `two_filters_are_one_filter_of_and`: Built from level 0: two filters are one filter of the level 0 `and` of their tests.
- `filter_and_its_opposite_split_the_list`: Built from level 0: a test and its level 0 `not` split a list in two, with nothing lost or counted twice.
- `filter_calls_the_test_once_per_element`: The test is called once for each element, in order: the calls made are the list itself.
- `filter_noting_nothing_is_filter`: With a test that keeps no notes this is the plain filter.
- `filter_first_time_keeps_no_repeats`: A test that remembers what it saw, "is this the first time?", never keeps an element that was already in its memory when it started.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/pipe` |
| Python | `implementations/python/level-1/pipe` |
| Go | `implementations/go/level-1/pipe` |
| Rust | `implementations/rust/level-1/src/pipe.rs` |
| lunna | `implementations/lunna/level-1/pipe.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/pipe` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

3 rows in `BUGS.md`: 2 failed the spec as it stood, 0 were choices where the spec was silent, 1 were missing parts, 0 were wrong statements in the spec. Rows 24, 404, 672.

## Spec

`specs/level-1/pipe/SPEC.md`, `specs/level-1/pipe/SCENARIOS.md`
