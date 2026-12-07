# 020 · fallback

Level 1 (Molecules) · family: Failure handling · introduced 2026-03-03

## What it is

Try the primary function; if it fails, try alternatives in order. Unlike retry (which repeats the same function), fallback tries different functions. The first one that succeeds wins.

## Interface

```
fallback(fn1, fn2, ..., fnN) → function(input) → result

Where:
  fn1..fnN: A → B (any may throw)
  result: the return value of the first fn that doesn't throw
```

## Built from

Imports no other brick.

## Used by

No other brick imports it.

## Rules proved

14 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `fallback_single`: A fallback of one function is that function.
- `fallback_first_success`: If the first function succeeds, its result comes out and nothing else is run.
- `fallback_first_fails`: If the first function fails, the answer is that of the fallback over the others.
- `fallback_runs_bounds`: At least one function is run, and never more than there are.
- `fallback_earlier_failed`: Every function run before the last one failed: the first success wins.
- `fallback_result_is_last_run`: What comes out is the outcome of the last function run: never an invented result, and when all fail, the last error, not the first.
- `fallback_all_fail_runs_all`: When every function fails, all of them were run.
- `fallback_succeeds_iff`: The fallback succeeds exactly when at least one of its functions does.
- `tryCatch_failure_gives_handler`: On failure the caller gets exactly what the handler gives for that error, including the handler's own failure: a handler that fails is not hidden.
- `tryCatch_rethrow_is_identity`: A handler that passes the error on changes nothing.
- `tryCatch_total_handler_never_fails`: A handler that always recovers means the call never fails.
- `fallback_two_is_tryCatch`: A fallback of two functions is a try-catch whose handler ignores the error and runs the second.
- `retry_is_fallback_over_attempts`: Retry is a fallback onto the same work again: with a caller that always retries, `n + 1` attempts give what a fallback over those attempts' outcomes gives, after as many runs.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/fallback` |
| Python | `implementations/python/level-1/fallback` |
| Go | `implementations/go/level-1/fallback` |
| Rust | `implementations/rust/level-1/src/fallback.rs` |
| lunna | `implementations/lunna/level-1/fallback.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/fallback` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/pure_diff.py`, 300 cases.

## Faults found

1 rows in `BUGS.md`: 1 failed the spec as it stood, 0 were choices where the spec was silent, 0 were missing parts, 0 were wrong statements in the spec. Rows 17.

## Spec

`specs/level-1/fallback/SPEC.md`, `specs/level-1/fallback/SCENARIOS.md`
