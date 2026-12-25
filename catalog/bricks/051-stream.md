# 051 · stream

Level 2 (Compounds) · family: Collections · introduced 2026-03-03

## What it is

(the spec gives no purpose)

## Interface

#### `stream(initial, nextFn) → stream`
Create infinite lazy stream.
```
stream(1, x => x + 1) → [1, 2, 3, ...]
```

#### `take(stream, n) → list`
Consume first n elements.
```
take(stream(1, x => x + 1), 5) → [1, 2, 3, 4, 5]
```

#### `map(stream, fn) → stream`
Apply function lazily to each element.
```
map(stream(1, x => x + 1), x => x * 2) → [2, 4, 6, ...]
```

#### `filter(stream, predicate) → stream`
Skip non-matching elements.
```
filter(stream(1, x => x + 1), x => x % 2 === 0) → [2, 4, 6, ...]
```

#### `repeat(value) → stream`
Infinite repeat of single value.
```
repeat(42) → [42, 42, 42, ...]
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

18 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `stream_take_gives_exactly_n`: `take n` gives exactly `n` elements: never more than asked, and a stream never runs out.
- `stream_take_kth`: The k-th element taken is the k-th element of the stream.
- `stream_take_looks_no_further`: Lazy: the answer of `take n` depends only on the first `n` elements.
- `stream_taking_more_only_adds`: Taking more only adds at the end: what was taken before is unchanged.
- `stream_starts_at_initial_and_steps`: The stream starts with the initial value, and each element is `next` of the one before.
- `stream_tail_is_stream_from_the_next`: Leaving out the first element of `stream(initial, next)` is `stream(next initial, next)`.
- `stream_repeat_take`: `repeat` gives the value `n` times.
- `stream_repeat_is_iterate_of_identity`: `repeat v` is the stream that starts at `v` and never moves.
- `stream_map_then_take`: Map then take is take then map: mapping changes each element and nothing else.
- `stream_map_identity_and_compose`: Mapping with "do nothing" changes nothing; two maps in a row are one map with both steps.
- `stream_skip_then_take`: Skipping `k` then taking `n` is taking `k + n` and dropping the first `k`.
- `stream_skip_zero_and_twice`: Skipping nothing changes nothing; skipping twice is skipping the sum.
- `stream_zip_then_take`: Zip pairs the elements position by position.
- `stream_filter_only_lets_matches_through`: Everything a filter lets through passes the test, and came from the stream.
- `stream_filter_keeps_the_order`: A filter keeps the order and invents nothing: its output is the stream with elements left out.
- `stream_filter_never_more_than_asked`: A filter never gives more than was asked for.
- `stream_filter_looking_further_only_adds`: Looking further down the stream only adds matches at the end.
- `stream_filter_that_passes_all`: A filter that lets everything through is no filter.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/stream` |
| Python | `implementations/python/level-2/stream` |
| Go | `implementations/go/level-2/stream` |
| Rust | `implementations/rust/level-2/src/stream.rs` |
| lunna | `implementations/lunna/level-2/stream.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/stream` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/stream_diff.py`, 300 cases.

## Faults found

8 rows in `BUGS.md`: 0 failed the spec as it stood, 7 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 113 to 119, 801.

## Spec

`specs/level-2/stream/SPEC.md`, `specs/level-2/stream/SCENARIOS.md`
