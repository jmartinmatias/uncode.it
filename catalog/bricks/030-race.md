# 030 · race

Level 1 (Molecules) · family: Failure handling · introduced 2026-03-03

## What it is

Run multiple async functions concurrently: first one to complete wins. The "competitive execution" primitive. Useful for timeouts, fallbacks, and redundant calls.

## Interface

```
race(fn1, fn2, ..., fnN) → function(input) → Promise<result>

Where:
  fn1..fnN: A → Promise<B>
  result: the resolved value of whichever fn resolves first
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

13 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `race_never_ends_iff`: The race never ends exactly when none of the work ever finishes.
- `race_winner_took_part`: The winner is one of the pieces of work, with its own outcome: nothing is invented...
- `race_winner_was_first`: ...and nothing else finished before it.
- `race_single`: A race of one is that piece of work.
- `raceSettled_succeeds_iff`: It succeeds exactly when at least one piece of work succeeds, whatever the others do: fail first, fail later, or never finish.
- `raceSettled_is_earliest_success`: The success that comes out is the earliest one.
- `raceSettled_fails_only_when_all_failed`: A failure comes out only when every piece of work has finished and none succeeded.
- `raceSettled_hangs`: With no success and one piece of work that never finishes, the settled race never ends.
- `race_success_implies_settled_success`: If the plain race is won by a success, the settled race succeeds too.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/race` |
| Python | `implementations/python/level-1/race` |
| Go | `implementations/go/level-1/race` |
| Rust | `implementations/rust/level-1/src/race.rs` |
| lunna | `implementations/lunna/level-1/race.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/race` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/race_diff.py`, 300 cases.

## Faults found

10 rows in `BUGS.md`: 9 failed the spec as it stood, 1 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 19 to 21, 407, 664, 716, 781 to 784.

## Spec

`specs/level-1/race/SPEC.md`, `specs/level-1/race/SCENARIOS.md`
