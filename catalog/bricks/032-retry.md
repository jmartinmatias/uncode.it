# 032 · retry

Level 1 (Molecules) · family: Failure handling · introduced 2026-03-03

## What it is

Fault-tolerant execution primitive. Wraps an operation and retries on failure with configurable strategy.

## Interface

```
retry(operation, options?) → result (or throws last error)

Where:
  operation:     () → result  (may fail/throw)
  options:
    maxAttempts:  integer (default 3)
    delayMs:      integer (default 1000)
    backoff:      "fixed" | "exponential" | "linear" (default "exponential")
    shouldRetry:  (error, attempt) → boolean (default: always true)
    onRetry:      (error, attempt) → void (optional callback)
```

## Built from

Imports no other brick.

## Used by

[fetcher](042-fetcher.md) (level 2), [api-client](054-api-client.md) (level 3), [pipeline](058-pipeline.md) (level 3), [worker](063-worker.md) (level 3).

A change here reaches 6 bricks in all. Beyond the ones above, through them: [data-pipeline](067-data-pipeline.md) (level 4), [web-service](073-web-service.md) (level 5).

## Rules proved

18 theorems in `proofs/lean/Uncode/Level1.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `retryFrom_attempts`: The attempts made lie between the first one and the last one allowed.
- `retry_attempts_bounds`: At least one attempt is always made, and never more than the limit.
- `retry_limit_zero_attempts`: A limit of zero is treated as one: exactly one attempt.
- `retryFrom_result_is_last`: What comes out is the outcome of the last attempt made: a result is never invented, and an error is the last attempt's own, not an earlier one.
- `retryFrom_earlier_failed`: Every attempt before the last one failed, with an error the caller said was worth retrying.
- `retry_first_success`: Work that succeeds on the first attempt is run once.
- `retry_limit_one`: A limit of one, or of zero, is the work itself, run once.
- `retryFrom_error_reason`: When an error comes out, it is for one of two reasons only: the attempts ran out, or the caller said not to try again.
- `retryFrom_stops_when_told`: When the caller says "do not retry" on attempt `k`, that is the last attempt: no wait, no more.
- `retryFrom_all_fail`: Work that always fails, with a caller that always retries: starting at attempt `k` with `fuel` attempts left, the last attempt is number `k + fuel` (from attempt 0 with `max` left, that is `max`).
- `waits_none_for_one_attempt`: One attempt means no waiting at all.
- `waitAfter_first`: The first wait is the base delay, under every strategy.
- `waitAfter_exponential_doubles`: Exponential waits double each time.
- `waits_total_fixed`: Total time spent waiting with a fixed delay.
- `waits_total_exponential`: Total time spent waiting with exponential backoff: one base delay short of the next wait.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-1/retry` |
| Python | `implementations/python/level-1/retry` |
| Go | `implementations/go/level-1/retry` |
| Rust | `implementations/rust/level-1/src/retry.rs` |
| lunna | `implementations/lunna/level-1/retry.lunna` |
| Reasoning pattern | `implementations/reasoning/level-1/retry` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/retry_diff.py`, 300 cases.

## Faults found

10 rows in `BUGS.md`: 5 failed the spec as it stood, 3 were choices where the spec was silent, 0 were missing parts, 2 were wrong statements in the spec. Rows 11 to 16, 715, 775 to 777.

## Spec

`specs/level-1/retry/SPEC.md`, `specs/level-1/retry/SCENARIOS.md`
