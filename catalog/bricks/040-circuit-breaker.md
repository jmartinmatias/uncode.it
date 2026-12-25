# 040 · circuit-breaker

Level 2 (Compounds) · family: Failure handling · introduced 2026-03-03

## What it is

(the spec gives no purpose)

## Interface

#### `circuitBreaker(fn, options) → fn`
Wrap function with circuit breaker.
```
circuitBreaker(fetchAPI, { failureThreshold: 5, timeout: 60000 })
```

#### States: closed → open → half-open → closed

#### Options
- `failureThreshold: n` — open after n failures
- `successThreshold: n` — close after n successes in half-open
- `timeout: ms` — when to retry (half-open). **In Python this is seconds:** `timeout=60.0`, not 60000, which would keep the breaker open for 16 hours; `failure_timeout` too

## Built from

Imports no other brick.

## Used by

[api-client](054-api-client.md) (level 3).

## Rules proved

12 theorems in `proofs/lean/Uncode/Level2.lean`, proved in Lean on a small model written by hand from the spec. The code is tested against these rules; it is not proved. Each rule that has a sentence of its own:

- `breaker_closed_lets_calls_through`: A closed breaker lets the call through.
- `breaker_open_refuses_without_calling`: An open breaker whose wait is not over refuses the call: the work is not run and nothing changes.
- `breaker_tries_again_after_the_wait`: Once the wait is over, the next call is let through as a trial.
- `breaker_success_resets_the_count`: A success while closed wipes the count of failures: only failures in a row count.
- `breaker_failure_below_the_limit_stays_closed`: A failure that does not reach the limit leaves the breaker closed, with one more counted.
- `breaker_opens_at_the_limit`: The failure that reaches the limit opens the breaker, at the time of that failure.
- `breaker_failed_trial_reopens`: One failed trial reopens the breaker and the wait starts again.
- `breaker_enough_good_trials_close`: Enough successful trials close the breaker, with nothing counted.
- `breaker_too_few_good_trials_stay_half_open`: Too few successful trials leave it half-open, with one more counted.
- `breaker_reset_closes`: Reset closes the breaker from any state, with nothing counted.
- `breaker_enough_failures_in_a_row_open_it`: The promise of the brick: from a closed breaker, enough failures in a row always open it, whenever they happen.

## How the code is held to the rules

| Language | Where |
|---|---|
| TypeScript | `implementations/typescript/level-2/circuit-breaker` |
| Python | `implementations/python/level-2/circuit-breaker` |
| Go | `implementations/go/level-2/circuit-breaker` |
| Rust | `implementations/rust/level-2/src/circuit_breaker.rs` |
| lunna | `implementations/lunna/level-2/circuit_breaker.lunna` |
| Reasoning pattern | `implementations/reasoning/level-2/circuit-breaker` |

Compared with the Lean definitions on random cases, in Python, TypeScript, Go, Rust and lunna (Rust and lunna as models of the rules): `scripts/circuit_breaker_diff.py`, 300 cases.

## Faults found

11 rows in `BUGS.md`: 6 failed the spec as it stood, 4 were choices where the spec was silent, 0 were missing parts, 1 were wrong statements in the spec. Rows 82 to 88, 714 to 715, 744, 793.

## Spec

`specs/level-2/circuit-breaker/SPEC.md`, `specs/level-2/circuit-breaker/SCENARIOS.md`
